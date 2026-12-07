import json
from pathlib import Path
from match import Match,demo_team
from spatial_replay import replay
from replay_motion import animate

if __name__=='__main__':
    match=Match(demo_team('Azul',75,True),demo_team('Verde',70),seed=42)
    frames=list(animate(replay(match)))
    Path('godot/replay.json').write_text(json.dumps(frames,separators=(',',':')),encoding='utf-8')
    print(len(frames),'frames exported')
