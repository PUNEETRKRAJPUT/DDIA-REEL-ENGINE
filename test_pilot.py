import unittest
import pilot
class PilotTests(unittest.TestCase):
    def test_all_scene_frames(self):
        for i,lesson in enumerate(pilot.LESSON):
            for j in range(len(lesson[2])):
                im,ar=pilot.layout(i,j)
                self.assertEqual(pilot.frame(im,ar,.2,.5).size,(1080,1920))
    def test_replication_story(self):
        self.assertEqual(pilot.states(1,0),('Home','Home'))
        self.assertEqual(pilot.states(1,1),('Office','Home'))
        self.assertEqual(pilot.states(3,1),('Office','Home'))
        self.assertEqual(pilot.states(5,1),('Office','Office'))
    def test_caption_stamp(self): self.assertEqual(pilot.stamp(61.125),'00:01:01,125')
    def test_replica_value_changes_after_apply_event(self):
        before,arrows=pilot.layout(5,1)
        stale,_=pilot.layout(5,0)
        value_box=(520,1080,825,1180)
        response_box=(245,640,750,745)
        in_flight=pilot.frame(before,arrows,.2,.5,(5,1))
        applied=pilot.frame(before,arrows,1.0,.5,(5,1))
        returned=pilot.frame(before,arrows,2.0,.5,(5,1))
        self.assertEqual(in_flight.crop(value_box).tobytes(),stale.crop(value_box).tobytes())
        self.assertEqual(applied.crop(value_box).tobytes(),before.crop(value_box).tobytes())
        self.assertEqual(applied.crop(response_box).tobytes(),stale.crop(response_box).tobytes())
        self.assertEqual(returned.crop(response_box).tobytes(),before.crop(response_box).tobytes())
    def test_no_network_imports(self):
        from pathlib import Path
        s=Path(pilot.__file__).read_text()
        for term in ('import requests','import urllib','api.openai.com','OPENAI_API_KEY'): self.assertNotIn(term,s)
if __name__=='__main__': unittest.main()
