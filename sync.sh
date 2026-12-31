#!/usr/bin/bash
# 플러그인, 설정을 새로 빌드하고 게임 PC 의 창작마당 애드온을 받아 servers/<서버>/ 로 배포한다. 로그, DB 는 남긴다.
# 실행 중인 서버는 빌드가 끝난 뒤 하나씩 내리고, 배포한 다음 다시 올린다. 꺼져 있던 서버는 배포만 한다.
# 사용법: ./sync.sh            # 모든 서버
#         ./sync.sh server1    # server1 만

set -euo pipefail
cd "$(dirname "$0")"

for repo in ../l4d2-sourcemod ../l4d2-settings; do
    echo "==> git pull -r: $repo"
    git -C "$repo" pull -r
done

# 게임 PC 가 꺼져 있어도 배포는 계속한다
if [ -f .env ] && grep -q '^GAME_PC=' .env; then
    echo "==> 창작마당 애드온 받기"
    uv run --env-file .env sync_workshop.py || echo "경고: 게임 PC 에서 받지 못함. 이전에 받은 애드온으로 계속함"
fi

uv run sync.py "$@"
