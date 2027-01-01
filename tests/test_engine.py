import sys,os,tempfile,unittest,subprocess,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ai-service"))
import engine
class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();engine.DATA=Path(cls.tmp.name)
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i","testsrc2=size=160x120:rate=15","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","2","-c:v","libx264","-c:a","aac",str(engine.DATA/"sample.mp4")],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def process(self,tool,params={},second=None):
        job={"_id":tool,"input":"sample.mp4","tool":tool,"params":params,"second":second}
        return engine.process(job,lambda p,s:None)
    def test_probe(self):self.assertAlmostEqual(engine.info(engine.DATA/"sample.mp4")[2],2,delta=.2)
    def test_path_guard(self):
        with self.assertRaises(ValueError):engine.path_for("../evil")
    def test_trim(self):
        out,_=self.process("trim",{"start":.2,"duration":1});self.assertAlmostEqual(engine.info(engine.DATA/out)[2],1,delta=.2)
    def test_resize(self):
        out,_=self.process("resize",{"width":320,"height":240});v=engine.info(engine.DATA/out)[1];self.assertEqual((v["width"],v["height"]),(320,240))
    def test_crop(self):
        out,_=self.process("crop",{"width":100,"height":80,"x":2,"y":2});v=engine.info(engine.DATA/out)[1];self.assertEqual((v["width"],v["height"]),(100,80))
    def test_speed(self):
        out,_=self.process("speed",{"speed":2});self.assertAlmostEqual(engine.info(engine.DATA/out)[2],1,delta=.3)
    def test_merge(self):
        out,_=self.process("merge",{},second="sample.mp4");self.assertAlmostEqual(engine.info(engine.DATA/out)[2],4,delta=.3)
    def test_audio(self):
        out,_=self.process("extract-audio");self.assertGreater((engine.DATA/out).stat().st_size,1000)
    def test_metadata(self):
        _,r=self.process("metadata");self.assertIn("streams",json.loads((engine.DATA/r).read_text()))
    def test_frame(self):
        out,_=self.process("frame",{"time":.5});self.assertEqual((engine.DATA/out).read_bytes()[:8],b"\x89PNG\r\n\x1a\n")
    def test_motion(self):
        if "motion" not in engine.available():self.skipTest("OpenCV unavailable")
        out,r=self.process("motion",{"threshold":20});self.assertTrue((engine.DATA/out).is_file());self.assertGreater(len(json.loads((engine.DATA/r).read_text())["events"]),0)
    def test_face(self):
        if "face" not in engine.available():self.skipTest("OpenCV unavailable")
        out,r=self.process("face");self.assertTrue((engine.DATA/out).is_file());self.assertEqual(json.loads((engine.DATA/r).read_text())["frames"],30)
    def test_filter(self):
        for t,p in [("rotate",{"angle":"90"}),("flip",{"axis":"horizontal"}),("compress",{"crf":28}),("convert",{"format":"webm"}),("reverse",{}),("freeze",{"seconds":1}),("loop",{"loops":2}),("fade",{"seconds":1}),("color",{"brightness":0,"contrast":1,"saturation":1}),("sharp",{"amount":1}),("denoise",{"strength":4}),("lowlight",{"gamma":1.3}),("stabilize",{}),("deflicker",{}),("text",{"text":"VisionStudio: test ' %"}),("mask",{"width":80,"height":60,"x":0,"y":0}),("pip",{}),("audio-denoise",{}),("normalize",{})]:
            with self.subTest(tool=t):
                out,_=self.process(t,p,second="sample.mp4");self.assertTrue((engine.DATA/out).stat().st_size>100)
if __name__=="__main__":unittest.main()
