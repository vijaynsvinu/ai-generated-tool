import subprocess, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from pipeline import compose, qa

def test_compose_and_qa():
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        for i, col in enumerate(["blue", "green"]):
            subprocess.run(["ffmpeg","-y","-f","lavfi","-i",f"color=c={col}:s=720x1280:d=9","-pix_fmt","yuv420p",str(t/f"c{i}.mp4")],check=True,capture_output=True)
        subprocess.run(["ffmpeg","-y","-f","lavfi","-i","sine=frequency=300:duration=18","-ar","44100",str(t/"v.wav")],check=True,capture_output=True)
        out = compose.compose([t/"c0.mp4", t/"c1.mp4"], t/"v.wav", t/"final.mp4")
        assert qa.technical(out) == []

def test_sameness():
    a = "fold a sheet of paper forty two times and the stack reaches the moon"
    assert qa.sameness(a, [a]) == 1.0
    assert qa.sameness(a, ["why compound interest beats saving harder every single year"]) < 0.1
