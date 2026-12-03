import base64
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = r"C:\Users\zhujieling11\AppData\Local\Programs\WorkBuddy\resources\app.asar.unpacked\resources\plugins\workbuddy-builtin\skills\buddy-multimodal-generation\scripts\buddy-multimodal-generation.py"
REF = os.path.join(HERE, "koharu_ref_Tpose_2D_clean.png")
TOKEN = os.environ["WB_TOKEN"]

b64 = base64.b64encode(open(REF, "rb").read()).decode()
sys.argv = [
    SCRIPT, "3d",
    "--image-base64", b64,
    "--model", "3.0",
    "--generate-type", "Normal",
    "--enable-pbr",
    "--face-count", "60000",
    "--max-poll-time", "600",
    "--token", TOKEN,
]
runpy.run_path(SCRIPT, run_name="__main__")
