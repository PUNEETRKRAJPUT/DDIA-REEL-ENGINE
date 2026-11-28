"""Offline media gate. Passing checks does not imply publication approval."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from fractions import Fraction

TIME = r'(\d{2}:\d{2}:\d{2},\d{3})'

def seconds(s):
    h, m, sec, ms = map(int, re.split('[:,]', s))
    return h * 3600 + m * 60 + sec + ms / 1000

def captions(path):
    blocks = path.read_text(encoding='utf-8').strip().split('\n\n')
    spans = []
    for i, block in enumerate(blocks, 1):
        lines = block.splitlines()
        match = re.fullmatch(TIME + r' --> ' + TIME, lines[1]) if len(lines) >= 3 else None
        if not match or lines[0] != str(i) or not ' '.join(lines[2:]).strip():
            raise ValueError(f'Invalid subtitle block {i}')
        spans.append((seconds(match[1]), seconds(match[2]), ' '.join(lines[2:])))
    return spans

def audit(video, voice_reviewed=False, visual_reviewed=False, technical_reviewed=False):
    video = Path(video)
    p = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video)]))
    v = next(s for s in p['streams'] if s['codec_type'] == 'video')
    a = next(s for s in p['streams'] if s['codec_type'] == 'audio')
    duration = float(p['format']['duration'])
    subs = captions(video.with_suffix('.srt'))
    decode = subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(video), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], capture_output=True)
    loud = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(video), '-vn', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True, check=True)
    m = re.search(r'\{\s*"input_i".*?\}', loud.stderr, re.S)
    stats = json.loads(m.group()) if m else {}
    lufs, peak = float(stats.get('input_i', '-inf')), float(stats.get('input_tp', 'inf'))
    checks = {
        'vertical_h264_1080p30': v['codec_name'] == 'h264' and (v['width'], v['height']) == (1080,1920) and Fraction(v['r_frame_rate']) == 30 and v['pix_fmt'] == 'yuv420p',
        'aac_audio': a['codec_name'] == 'aac',
        'duration_60_to_180_seconds': 60 <= duration <= 180,
        'audio_video_match': abs(float(v['duration']) - float(a['duration'])) <= 0.10,
        'full_decode': decode.returncode == 0,
        'captions_cover_timeline': abs(subs[0][0]) <= .10 and abs(subs[-1][1] - duration) <= .10 and all(b > a and (i == 0 or abs(a - subs[i-1][1]) <= .10) for i,(a,b,_) in enumerate(subs)),
        'caption_reading_speed_under_24_chars_per_second': all(len(t)/(b-a) <= 24 for a,b,t in subs if b>a),
        'audio_loudness_and_peak': -20 <= lufs <= -13 and peak <= -1.0,
    }
    # These are explicit review attestations, not inferred from media metadata.
    reviews = {'natural_narration_listening': voice_reviewed, 'visual_motion_and_readability': visual_reviewed, 'source_and_claim_review': technical_reviewed}
    return {'duration_seconds': duration, 'caption_count': len(subs), 'integrated_lufs': lufs, 'true_peak_dbtp': peak, 'automated_checks': checks, 'review_attestations': reviews, 'media_pass': all(checks.values()), 'publish_ready': all(checks.values()) and all(reviews.values())}

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video'); p.add_argument('--output')
    args = p.parse_args()
    report = audit(args.video)
    result = json.dumps(report, indent=2, allow_nan=False)
    if args.output: Path(args.output).write_text(result+'\n', encoding='utf-8')
    print(result)
    raise SystemExit(0 if report['media_pass'] else 1)
