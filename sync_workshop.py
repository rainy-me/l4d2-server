import base64
import os
import re
import subprocess
import sys

from sync import WORKSHOP

# 비밀번호를 묻지 않는다. SSH 키 로그인이 되어 있어야 한다.
SSH_OPTIONS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]


def env(name: str) -> str:
    return os.environ.get(name) or sys.exit(
        f".env 에 {name} 를 적으세요 (.env.example 참고)"
    )


def list_remote(host: str, folder: str) -> dict[str, tuple[int, int]]:
    """게임 PC 의 {파일 이름: (크기, 수정 시각)}"""
    quoted = folder.replace("'", "''")
    script = f"""
        $ErrorActionPreference = 'Stop'
        $ProgressPreference = 'SilentlyContinue'
        try {{
            Get-ChildItem -LiteralPath '{quoted}' -Filter *.vpk -File | ForEach-Object {{
                '{{0}} {{1}} {{2}}' -f $_.Name, $_.Length,
                    ([DateTimeOffset]$_.LastWriteTimeUtc).ToUnixTimeSeconds()
            }}
        }} catch {{ exit 1 }}"""
    # 따옴표, 공백, 백슬래시가 깨지지 않도록 UTF-16 base64 로 넘긴다
    encoded = base64.b64encode(script.encode("utf-16-le")).decode()
    command = f"powershell -NoProfile -EncodedCommand {encoded}"
    result = subprocess.run(
        ["ssh", *SSH_OPTIONS, host, command],
        check=False,  # 실패는 아래에서 직접 안내
        stdout=subprocess.PIPE,
        text=True,
    )
    if result.returncode:
        sys.exit(f"게임 PC 의 폴더를 읽지 못함: {host} {folder}")
    # 창작마당 파일 이름은 항상 <숫자 ID>.vpk
    found = re.findall(r"^(\d+\.vpk) (\d+) (\d+)\s*$", result.stdout, re.MULTILINE)
    return {name: (int(size), int(mtime)) for name, size, mtime in found}


def download(host: str, folder: str, names: list[str]) -> None:
    """workshop/ 로 받는다. 다 받은 뒤에만 .vpk 이름을 붙여, 중간에 끊겨도 깨진 파일이 서버로 가지 않는다."""
    remote = "/" + folder.replace("\\", "/")
    # -p: 수정 시각을 유지해야 다음 실행 때 같은 파일을 건너뛴다
    batch = "".join(f'get -p "{remote}/{n}" "{WORKSHOP / n}.part"\n' for n in names)
    result = subprocess.run(
        ["sftp", "-q", *SSH_OPTIONS, "-b", "-", host],
        check=False,  # 실패는 아래에서 직접 안내
        input=batch,
        stdout=subprocess.DEVNULL,
        text=True,
    )
    if result.returncode:
        sys.exit("다운로드 실패")
    for name in names:
        (WORKSHOP / f"{name}.part").replace(WORKSHOP / name)


def main() -> None:
    """workshop/ 을 게임 PC 의 폴더와 똑같이 맞춘다. 서버에는 sync.py 가 배포할 때 넣는다."""
    host, folder = env("GAME_PC"), env("GAME_PC_WORKSHOP").rstrip("\\/")
    WORKSHOP.mkdir(exist_ok=True)

    remote = list_remote(host, folder)
    if not remote:
        # 경로가 잘못됐을 때 애드온을 모두 지우지 않도록 멈춘다
        sys.exit(f"게임 PC 에 vpk 가 없음: {folder}")

    stats = {p.name: p.stat() for p in WORKSHOP.glob("*.vpk")}
    local = {name: (st.st_size, int(st.st_mtime)) for name, st in stats.items()}
    changed = sorted(name for name in remote if remote[name] != local.get(name))
    removed = sorted(local.keys() - remote.keys())

    if changed:
        size = sum(remote[name][0] for name in changed) / 1024**2
        print(f"받는 중: {len(changed)}개, {size:.1f} MB", flush=True)
        download(host, folder, changed)
    for name in changed:
        print(f"  {'변경' if name in local else '추가'}: {name}")
    for name in removed:
        (WORKSHOP / name).unlink()
        print(f"  삭제: {name}")
    if not changed and not removed:
        print("바뀐 애드온 없음")


if __name__ == "__main__":
    main()
