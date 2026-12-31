# l4d2-server

Left 4 Dead 2 데디케이티드 서버를 띄우기 위한 저장소입니다.

- `Dockerfile`  
  SteamCMD로 L4D2 서버를 설치한 기본 이미지(`l4d2`). 설정은 환경 변수로 받습니다.  
  `docker compose build` 로 빌드합니다.  
  자세한 사용법은 [README_Dockerfile.md](README_Dockerfile.md) 참고.
- `docker-compose.yml`  
  서버마다 `servers/<서버>/` 의 `addons/`, `cfg/` 등을 바인드 마운트해 서버를 띄웁니다.  
  서버끼리 파일을 공유하지 않으므로 로그, DB, 자동 생성 설정이 섞이지 않습니다.
- `sync.py` / `sync.sh`  
  별도 저장소(`l4d2-sourcemod`, `l4d2-settings`)에서 플러그인, 설정 파일을 가져와 임시 폴더에서 한 번 빌드(플러그인 컴파일 포함)한 뒤,
  `servers/<서버>/` 로 복사합니다. `./sync.sh server1` 처럼 서버를 지정하면 그 서버만 갱신합니다.  
  `addons/sourcemod/logs`, `addons/sourcemod/data/sqlite` 는 서버가 만든 데이터라 동기화해도 남겨둡니다.  
  그 외에 `servers/<서버>/` 의 `addons/`, `cfg/`, `ems/`, `host.txt`, `motd.txt` 는 **지우고 새로 만듭니다**. 직접 고친 내용, 자동 생성된 `cfg/sourcemod` 설정, `ems/` 에 저장된 데이터도 사라지므로, 유지할 설정은 `overlay/` 에 두세요.  
  실행 중인 서버는 빌드가 끝난 뒤 하나씩 내리고, 파일을 바꾼 다음 다시 올립니다. 꺼져 있던 서버는 파일만 바꾸고 켜지 않습니다.
- `redeploy.sh`  
  컨테이너와 `servers/<서버>/` 를 통째로 지우고 새로 배포합니다(`./sync.sh --recreate`). 로그, DB 도 지워집니다.  
  빌드가 끝난 뒤에 서버를 하나씩 내리므로, 빌드가 실패하면 서버는 그대로 돌아갑니다.
- `sync_workshop.py`  
  게임 PC에서 구독한 창작마당 애드온을 `workshop/`으로 받아옵니다. `sync.sh`가 배포하기 전에 실행합니다.  
  자세한 내용은 [창작마당 애드온 동기화](#창작마당-애드온-동기화) 참고.
- `overlay/`  
  이 저장소에만 있는 파일. `overlay/common/` 은 모든 서버에, `overlay/<서버>/` 는 그 서버에만 적용됩니다(뒤에 적용되어 덮어씀).  
  `server.cfg` 는 공통으로 하나만 두고, 서버마다 다른 값은 `overlay/<서버>/cfg/sourcemod/server_override.cfg` 에 적으세요. `server.cfg` 마지막에 실행됩니다.  
  서버를 늘리려면 `overlay/<서버>/` 폴더를 만들고 `docker-compose.yml` 에 서비스를 추가하세요.  
  플러그인 소스(`.sp`)는 `overlay/common/` 에만 두세요. 컴파일은 공통 빌드에서 한 번만 합니다.
- `접속자_가이드.md`  
  서버에 접속하는 사람이 쾌적하게 플레이하기 위한 클라이언트 준비 사항.  
  자세한 내용은 [접속자\_가이드.md](접속자_가이드.md) 참고.

## 시작하기

준비물: Linux 호스트, `git`, Docker Compose, [uv](https://docs.astral.sh/uv/)

1. 세 저장소를 같은 폴더에 나란히 클론합니다.

   ```shell
   git clone https://github.com/rainy-me/l4d2-server.git
   git clone https://github.com/rainy-me/l4d2-settings.git
   git clone https://github.com/rainy-me/l4d2-sourcemod.git
   cd l4d2-server
   ```

2. Steam 그룹에 연결하거나 창작마당 애드온을 동기화하려면 `.env`를 만들고 값을 채웁니다. 둘 다 쓰지 않으면 건너뛰세요.

   ```shell
   cp .env.example .env
   ```

3. 서버 파일을 만든 뒤 서버를 띄웁니다.

   ```shell
   ./sync.sh
   docker compose up -d
   ```

> [!IMPORTANT]
> 반드시 `./sync.sh`를 먼저 실행하세요.  
> `servers/`가 없는 상태로 서버를 띄우면 Docker가 `server.cfg`, `motd.txt` 같은 파일 자리에 빈 폴더를 만듭니다.

## 창작마당 애드온 동기화

맵을 구독하고 게임 PC에서 다운로드가 끝난 뒤 실행하세요. 켜져 있는 서버는 재시작되므로 접속자가 있으면 끊깁니다.

```shell
./sync.sh
```

- 게임 PC가 꺼져 있으면 경고만 하고, 이전에 받은 애드온으로 배포합니다.
- 처음 한 번만 `.env`에 게임 PC의 SSH 주소(`GAME_PC`)와 애드온 폴더(`GAME_PC_WORKSHOP`)를 적으세요. 예시는 `.env.example`에 있습니다. 게임 PC는 Windows OpenSSH 서버가 켜져 있고 SSH 키로 로그인할 수 있어야 합니다.
- 폴더 전체를 맞춥니다. 새로 구독한 것은 추가하고, 구독을 취소해 폴더에서 없어진 것은 서버에서도 지웁니다. 바뀐 파일만 받습니다.
- 맵이 아닌 애드온도 모두 들어갑니다. 스킨, HUD, 사운드는 서버에 거의 영향이 없지만, 스크립트가 든 애드온은 서버의 게임 플레이를 바꿉니다.
- `overlay/`에 같은 ID의 vpk가 있으면 `overlay/`의 파일을 씁니다.
- 접속자도 각자 같은 맵을 구독해야 합니다. 필요한 아이템이 있는 맵은 **모두 구독**을 누르세요.

## Rainy의 저장소

- [l4d2-server](https://github.com/rainy-me/l4d2-server): Left 4 Dead 2 데디케이티드 서버 구성 모음
- [l4d2-settings](https://github.com/rainy-me/l4d2-settings): Left 4 Dead 2 설정 모음
- [l4d2-sourcemod](https://github.com/rainy-me/l4d2-sourcemod): Left 4 Dead 2 SourceMod 구성 모음
