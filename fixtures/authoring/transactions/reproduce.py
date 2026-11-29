#!/usr/bin/env python3
"""Reproduce the three lessons against a cached, network-isolated postgres:18 image."""

from contextlib import contextmanager
import json
import subprocess
import time


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=30).strip()


@contextmanager
def database():
    container = docker("run", "-d", "--rm", "--pull", "never", "--network", "none",
                       "-e", "POSTGRES_HOST_AUTH_METHOD=trust", "postgres:18")
    prefix = ["docker", "exec", "-i", container, "psql", "-XqAt", "-h", "127.0.0.1", "-U", "postgres"]

    def query(statement):
        return subprocess.run(prefix + ["-v", "ON_ERROR_STOP=1", "-c", statement], check=True,
                              capture_output=True, text=True, timeout=12).stdout.strip()

    @contextmanager
    def session():
        with subprocess.Popen(prefix, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True) as process:
            try:
                send(process, "SET statement_timeout='10s';")
                yield process
            finally:
                process.stdin.close()
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=10)

    try:
        for _ in range(50):
            try:
                if query("SELECT 1") == "1":
                    break
            except subprocess.CalledProcessError:
                time.sleep(.2)
        else:
            raise RuntimeError("PostgreSQL did not start")
        yield query, session
    finally:
        subprocess.run(["docker", "stop", "--time", "1", container], check=True,
                       capture_output=True, timeout=15)


def send(process, sql):
    process.stdin.write(sql + "\n")
    process.stdin.flush()


def line(process):
    return process.stdout.readline().strip()


def expect(process, value):
    actual = line(process)
    if actual != value:
        raise AssertionError(f"expected {value!r}, got {actual!r}")


def wait_for_lock(query, name):
    for _ in range(50):
        if query("SELECT count(*) FROM pg_stat_activity WHERE application_name = "
                 f"'{name}' AND wait_event_type='Lock'") == "1":
            return
        time.sleep(.05)
    raise AssertionError(f"No lock wait observed for {name}")


def mvcc(query, session):
    query("CREATE TABLE price(id int PRIMARY KEY, amount int); INSERT INTO price VALUES (1,500);")
    seen = {}
    for level, start, end, second in (("REPEATABLE READ", 500, 550, 500),
                                       ("READ COMMITTED", 500, 550, 550)):
        query("UPDATE price SET amount=500 WHERE id=1;")
        with session() as reader:
            send(reader, f"BEGIN ISOLATION LEVEL {level}; SELECT amount FROM price WHERE id=1;")
            expect(reader, str(start))
            query(f"UPDATE price SET amount={end} WHERE id=1;")
            send(reader, "SELECT amount FROM price WHERE id=1; COMMIT;")
            expect(reader, str(second))
        current = query("SELECT amount FROM price WHERE id=1;")
        assert current == str(end)
        seen[level] = [start, second, int(current)]
    return seen


def write_skew(query, session):
    query("CREATE TABLE on_call(name text PRIMARY KEY, available bool); "
          "INSERT INTO on_call VALUES ('Nila',true),('Ravi',true);")
    seen = {}
    for level in ("REPEATABLE READ", "SERIALIZABLE"):
        query("UPDATE on_call SET available=true;")
        with session() as a, session() as b:
            for peer in (a, b):
                send(peer, f"BEGIN ISOLATION LEVEL {level}; SELECT count(*) FROM on_call WHERE available;")
                expect(peer, "2")
            send(a, "UPDATE on_call SET available=false WHERE name='Nila';")
            send(b, "UPDATE on_call SET available=false WHERE name='Ravi';")
            for peer in (a, b):
                send(peer, "COMMIT;\n\\echo :SQLSTATE")
            states = sorted((line(a), line(b)))
        remaining = int(query("SELECT count(*) FROM on_call WHERE available;"))
        assert (remaining, states) == (
            (0, ["00000", "00000"]) if level == "REPEATABLE READ" else (1, ["00000", "40001"])
        )
        seen[level] = {"available": remaining, "commit_sqlstates": states}
    return seen


def deadlock(query, session):
    query("CREATE TABLE bins(id int PRIMARY KEY, quantity int); INSERT INTO bins VALUES (7,10),(8,10);")
    with session() as a, session() as b:
        send(a, "SET application_name='reel-write-a'; BEGIN; "
                "UPDATE bins SET quantity=quantity-1 WHERE id=7 RETURNING id;")
        expect(a, "7")
        send(b, "BEGIN; UPDATE bins SET quantity=quantity-1 WHERE id=8 RETURNING id;")
        expect(b, "8")
        send(a, "UPDATE bins SET quantity=quantity+1 WHERE id=8;\n\\echo :SQLSTATE\nCOMMIT;")
        wait_for_lock(query, "reel-write-a")
        send(b, "UPDATE bins SET quantity=quantity+1 WHERE id=7;\n\\echo :SQLSTATE\nCOMMIT;")
        a_state, b_state = line(a), line(b)
    assert sorted((a_state, b_state)) == ["00000", "40P01"]
    survivor = query("SELECT string_agg(quantity::text, ',' ORDER BY id) FROM bins;")
    source, target = (7, 8) if a_state == "40P01" else (8, 7)
    query("BEGIN; SELECT id FROM bins WHERE id IN (7,8) ORDER BY id FOR UPDATE; "
          f"UPDATE bins SET quantity=quantity-1 WHERE id={source}; "
          f"UPDATE bins SET quantity=quantity+1 WHERE id={target}; COMMIT;")
    final = query("SELECT string_agg(quantity::text, ',' ORDER BY id) FROM bins;")
    assert survivor in ("9,11", "11,9") and final == "10,10"
    return {"sqlstates": sorted((a_state, b_state)), "survivor_balance": survivor, "after_full_retry": final}


def main():
    with database() as (query, session):
        print(json.dumps({"server": query("SHOW server_version"), "mvcc": mvcc(query, session),
                          "write_skew": write_skew(query, session), "deadlocks": deadlock(query, session)},
                         indent=2))


if __name__ == "__main__":
    main()
