import unittest
from match import Match,demo_team
from spatial_replay import replay
from replay_motion import animate,Playback

class ReplayTests(unittest.TestCase):
    def test_replay(self):
        m=Match(demo_team('Azul'),demo_team('Verde'),seed=42)
        frames=replay(m)
        self.assertEqual(len(frames),90)
        self.assertEqual(frames[-1]['score'],m.score)
        animated=list(animate(frames))
        self.assertEqual(len(animated),1080)
        self.assertEqual(animated[-1]['score'],m.score)
        for f in animated:
            for x,y in list(f['players'].values())+[f['ball']]:
                self.assertTrue(0<=x<=105 and 0<=y<=68)
        self.assertEqual([e for f in animated for e in f['events']],m.events)
    def test_playback(self):
        p=Playback(list(range(100)))
        self.assertEqual(p.tick(1),12)
        p.paused=True
        self.assertEqual(p.tick(1),12)
        p.paused=False
        p.set_speed(4)
        self.assertEqual(p.tick(1),60)
        self.assertEqual(p.tick(100),99)
if __name__=='__main__': unittest.main()
