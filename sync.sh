#!/usr/bin/bash
# 플러그인, 설정을 새로 빌드해 servers/<서버>/ 로 배포한다. 로그, DB 는 남긴다.
# 실행 중인 서버는 빌드가 끝난 뒤 하나씩 내리고, 배포한 다음 다시 올린다. 꺼져 있던 서버는 배포만 한다.
# 사용법: ./sync.sh            # 모든 서버
#         ./sync.sh server1    # server1 만

set -euo pipefail
cd "$(dirname "$0")"

for repo in ../l4d2-sourcemod ../l4d2-settings; do
    echo "==> git pull -r: $repo"
    git -C "$repo" pull -r
done

uv run sync.py "$@"
