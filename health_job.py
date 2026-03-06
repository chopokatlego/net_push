import os
from pyats.easypy import run

def main(runtime):
    run(
        testscript=os.path.join(os.path.dirname(__file__), 'health_check.py'),
        runtime=runtime,
        taskid='Network Health Check - Before & After Config Push'
    )
