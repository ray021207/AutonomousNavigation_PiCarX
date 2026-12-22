import struct
import tempfile
import unittest
from pathlib import Path
from src.voice.wake import WakeGate
from src.voice.utterance import Segmenter, BLOCK
from src.runtime.assistant import Assistant
from src.mapping.semantic_map import SemanticMap
from src.mapping.teach import teach
from src.navigation.local_grid import OccupancyGrid
from src.navigation.arc_preview import candidates
from src.navigation.route_rehearsal import rehearse
from src.navigation.planner import plan_goal
from src.voice.intent_parser import parse_command


def graph():
    g=SemanticMap()
    g.add_viewpoint("hall")
    g.add_viewpoint("kitchen")
    g.add_viewpoint("bedroom")
    g.connect("hall","kitchen",confirmed=True)
    g.connect("kitchen","bedroom",confirmed=True)
    return g


class IntegrationTests(unittest.TestCase):
    def test_dormant_goal(self):
        self.assertEqual(WakeGate().accept("go to kitchen").kind,"IGNORE")
    def test_wake_then_goal(self):
        w=WakeGate()
        self.assertEqual(w.accept("Hello, Iris!").kind,"WAKE")
        self.assertEqual(w.accept("go to the kitchen").goal.destination,"kitchen")
        self.assertEqual(w.accept("go to bedroom").kind,"IGNORE")
    def test_same_utterance(self):
        self.assertEqual(WakeGate().accept("Hello Iris, go to the bedroom").goal.destination,"bedroom")
    def test_not_wake(self):
        self.assertEqual(WakeGate().accept("I heard hello iris").kind,"IGNORE")
        self.assertEqual(WakeGate().accept("hello irish").kind,"IGNORE")
    def test_stop(self):
        w=WakeGate()
        w.accept("hello iris")
        self.assertEqual(w.accept("stop").kind,"STOP")
        self.assertEqual(w.accept("go to kitchen").kind,"IGNORE")
    def test_expiry(self):
        w=WakeGate(); w.accept("hello iris"); w.reset()
        self.assertEqual(w.accept("go to kitchen").kind,"IGNORE")
    def test_invalid_disarms(self):
        w=WakeGate(); w.accept("hello iris")
        self.assertEqual(w.accept("dance").kind,"INVALID")
        self.assertEqual(w.accept("go to kitchen").kind,"IGNORE")
    def test_preview(self):
        a=Assistant(graph(),"hall")
        self.assertIn("hall, then kitchen, then bedroom",a.handle("hello iris go to bedroom"))
        self.assertIsNotNone(a.pending)
        a.handle("stop"); self.assertIsNone(a.pending)
    def test_unknown_start(self):
        self.assertIn("current location",Assistant(graph()).handle("hello iris go to kitchen"))
    def test_unknown_destination(self):
        self.assertIn("not mapped",Assistant(graph(),"hall").handle("hello iris go to bathroom"))
    def test_segment(self):
        s=Segmenter(threshold=500)
        quiet=b"\x00\x00"*BLOCK
        loud=struct.pack("<"+"h"*BLOCK,*([1000]*BLOCK))
        for _ in range(20): self.assertIsNone(s.feed(quiet))
        for _ in range(5): self.assertIsNone(s.feed(loud))
        for _ in range(29): self.assertIsNone(s.feed(quiet))
        self.assertIsNotNone(s.feed(quiet))
        self.assertIsNone(s.feed(quiet))
    def test_bad_pcm(self):
        with self.assertRaises(ValueError): Segmenter().feed(b"bad")
    def test_teach(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"map.json"
            def capture(image):
                image.parent.mkdir(parents=True,exist_ok=True); image.write_bytes(b"fake")
            teach(p,"kitchen",["room"],capture)
            self.assertEqual(SemanticMap.load(p).match("kitchen"),("kitchen",))
            with self.assertRaises(ValueError): teach(p,"kitchen",[],capture)
    def test_failed_capture_no_map(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"map.json"
            with self.assertRaises(RuntimeError): teach(p,"a",[],lambda _:None)
            self.assertFalse(p.exists())
    def test_blocked_rehearsal(self):
        g=graph(); goal=parse_command("go to bedroom")
        s,log=rehearse(plan_goal(g,"hall",goal),goal,[(60,.01,"kitchen"),(15,.01,None),(80,.01,"bedroom")])
        self.assertEqual(log,[("NAVIGATING",10),("BLOCKED",0)])
    def test_wrong_viewpoint(self):
        g=graph(); goal=parse_command("go to bedroom")
        s,log=rehearse(plan_goal(g,"hall",goal),goal,[(60,.01,"bedroom")])
        self.assertEqual(log,[("LOCALIZATION_LOST",0)])
    def test_stale_rehearsal(self):
        g=graph(); goal=parse_command("go to bedroom")
        _,log=rehearse(plan_goal(g,"hall",goal),goal,[(60,.5,None)])
        self.assertEqual(log,[("BLOCKED",0)])
    def test_arc_open(self):
        grid=OccupancyGrid(["."*21]*21)
        a=candidates(grid,row=10,col=10,heading_rad=0,goal_row=10,goal_col=15,
                     resolution_m=.1,wheelbase_m=.15,length_m=.3,clearance_cells=1)
        self.assertEqual(a[0].steering_deg,0)
    def test_arc_unknown(self):
        grid=OccupancyGrid(["."*11+"?"*10]*21)
        a=candidates(grid,row=10,col=9,heading_rad=0,goal_row=10,goal_col=15,
                     resolution_m=.1,wheelbase_m=.15,length_m=.3,clearance_cells=1,
                     steering_angles=(0,))
        self.assertEqual(a,())


if __name__=="__main__":
    unittest.main()
