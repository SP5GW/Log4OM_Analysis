"""Move the Log4OM skills into Codex's project discovery folder."""

import re
from pathlib import Path

SKILL_NAMES = ('dxcc-gap-report', 'log4om-chat-analysis', 'prepare-log4om-snapshot')


def migrate_skills(project: Path) -> None:
    project = project.resolve(strict=True)
    old_root = project / 'skills'
    agents = project / '.agents'
    new_root = agents / 'skills'
    for folder in (old_root, agents, new_root):
        if folder.resolve() != folder:
            raise ValueError(f'Cannot move skills through a redirected folder: {folder}')

    moves = []
    for name in SKILL_NAMES:
        old = old_root / name
        new = new_root / name
        if old.resolve() != old or new.resolve() != new:
            raise ValueError(f'Cannot move a redirected skill: {name}')
        if old.exists() and new.exists():
            raise FileExistsError(f'Both copies of {name} exist. Resolve the duplicate before retrying.')
        skill = old if old.exists() else new
        if not (skill / 'SKILL.md').is_file():
            raise FileNotFoundError(f'Missing skill file: {skill / "SKILL.md"}')
        if skill == old:
            moves.append((old, new))

    new_root.mkdir(parents=True, exist_ok=True)
    for old, new in moves:
        old.rename(new)

    for name in SKILL_NAMES:
        skill = new_root / name / 'SKILL.md'
        original = skill.read_bytes()
        updated = re.sub(rb'\]\(\.\./\.\./(?!\.\./)', b'](../../../', original)
        if updated != original:
            skill.write_bytes(updated)

    for filename in ('README.md', 'Agents.md'):
        document = project / filename
        original = document.read_bytes()
        updated = original
        for name in SKILL_NAMES:
            link = f'skills/{name}/SKILL.md'.encode()
            updated = re.sub(rb'(?<![./])' + re.escape(link), b'.agents/' + link, updated)
        if updated != original:
            document.write_bytes(updated)


if __name__ == '__main__':
    try:
        migrate_skills(Path(__file__).parent)
    except (OSError, ValueError) as error:
        raise SystemExit(f'Skill migration stopped: {error}') from error
    print('Project skills are in .agents/skills. Restart Codex and open /skills.')
