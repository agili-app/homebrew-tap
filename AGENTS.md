# Agili Homebrew Tap、Scoop Bucket 与发布流水线

这是独立 Git 仓库（在官网中作为 `tap/` 子模块），负责 TinyMD / Metrix.Bar 的公共发布、Homebrew Cask 与 Scoop 清单。产品构建契约分别见 TinyMD 的 `docs/architecture/updates.md` 和 Metrix.Bar 的 `memos/release.md`，安装说明见 `README.md`。

## 文档

- `README.md` 保持极简，以安装说明为主；日常开发尽量不修改，不添加内部发布、存储或维护细节。开发约定写入本文件。

## 验证

- 发布脚本统一使用 uv（Python 版本以 `.python-version` 为准，依赖与哈希锁在 `pyproject.toml` / `uv.lock`，不回退系统 `python3`），按 CI 锁文件同步：`uv sync --frozen --no-build`。
- Python 语法检查：`uv run --frozen python -c 'import ast,pathlib; files=list(pathlib.Path("scripts/release").glob("*.py")); [ast.parse(p.read_text(), filename=str(p)) for p in files]; print(f"checked {len(files)} scripts")'`，不导入或执行发布模块。
- `scripts/` 下不新增或保留测试脚本；验证使用语法检查与必要的临时离线检查，临时检查脚本放在仓库外。
- Cask 语法检查：`for cask in Casks/*.rb; do ruby -c "$cask" || exit; done`；修改后同时 `git diff --check`。这些检查不等于原生打包、签名或发布端到端验证。

## 标准源码构建契约

- 产品注册统一在 `scripts/release/common.py` 的 `PRODUCTS`：配置源码 `repo`、存储 `prefix`、应用名称与标识等 `bundle` 信息、`updater`（仅支持 `gpui` / `mygo`）与 GitHub secret/variable 的名称映射 `credentials`。注册信息和 `plan` 的 `credentials` JSON 输出只能含名称，不含凭据值。workflow 的 `product` 为字符串输入，由 CLI 按 registry 校验；不添加产品条件分支，不传入完整 `secrets`。
- 更新公钥、签名 identity 和 Apple team 取 GitHub Variables。更新私钥、签名与公证凭据、私有源码令牌、R2 凭据及部署 webhook 使用 `release` 环境 Secrets。部署 webhook 只在 stable 同步清单成功后注入，不放入命令行或日志。Apple 签名与公证默认共享 `APPLE_TEAM_ID`、`MACOS_SIGNING_IDENTITY`、`DEVELOPER_ID_P12_BASE64`、`DEVELOPER_ID_P12_PASSWORD`、`NOTARY_ASC_KEY_ID`、`NOTARY_ASC_ISSUER_ID`、`NOTARY_ASC_PRIVATE_KEY`（原始 p8 PEM 的 Base64）（按需可在 `PRODUCTS` 中逐产品覆盖）；TinyMD 与 Metrix.Bar 均使用 `<TEAM_ID>.*` macOS App Group，不配置 profiles。
- `plan` 读取完整源码 SHA 对应的 `scripts/release/platforms.json` 与 `scripts/release/packages.json`（均在 `plan` 阶段校验），构建 checkout 固定到该 SHA；`runs-on` 直接采用经过 `RUNNERS` 白名单验证的 `matrix.runner`，macOS 目标仅允许 `ubuntu-24.04-arm`。`packages.json` 声明产品的 Homebrew Cask 与 Scoop 清单元数据、变体关系和安装/卸载钩子，`stable` 发布后写入私有 `control.json` 的 `stablePackages`，供 `sync_cask.py` / `sync_scoop.py` 通用渲染，tap 不硬编码产品元数据；所有 token 必须在产品命名空间内（等于产品名或以 `<product>-` 开头）。
- 同一 SHA 下必须提供 `scripts/release/setup/action.yml` composite action，inputs 为 `platform`、`arch`。源码 setup 负责 宿主 Go/Rust 选择、系统依赖、公共工具安装与公共依赖缓存校验，引用的第三方 Action 必须锁完整 SHA，下载二进制验证版本/可用性。tap 已删除旧 `bootstrap.py` / `cache_guard.py`，对应职责迁入源码；setup/cache 不读取或安装发布凭据，不接收 R2 配置。
- `platforms.json` 须声明 `"signing": "detached-v1"`，`plan` 在预留版本前拒绝旧契约。构建只调用 `python scripts/release/build.py --platform PLATFORM --arch ARCH --update-version VERSION --display-version VERSION --build-seq SEQ --channel CHANNEL --output-dir ABSOLUTE_PATH --unsigned`。产品脚本读取 `RELEASE_UPDATE_PUBLIC_KEY` 和 macOS 的 `DEVELOPMENT_TEAM`，输出原生文件、打包资源与 `release.json`，不接收更新私钥、签名会话或公证凭据。
- `RELEASE_WORKSPACE` 是绝对 `.release-output` 路径。源码自行将 `CARGO_TARGET_DIR` / `GOCACHE` 等编译输出放在其中；不将源码、target、GOCACHE、私钥或私有日志写进公共 cache。允许缓存经源码 setup 验证的公共依赖下载，Rust Git 依赖和 Cargo credentials 不缓存，Go 只使用公开 proxy/sumdb，不允许私有模块或 credentialed fallback。
- `sign` 在独立的 GitHub 托管 runner 上只检出 tap 和锁定的打包工具。`receive` 核对预留记录、目标和构建任务输出的 SHA-256，下载并校验基线。`signing.py prepare` 先检查输入目录、版本、架构和打包工具，再导入签名凭据。不得在此任务执行产品脚本、应用程序或恢复产品缓存。
- 通用签名工具版本与摘要集中在 `signing_tools.py`。MyGO 只在校验过的公开模块上覆盖 5 个补丁文件。`MYGO_MODULES` 用 `config.go` 和 `nsis.go` 的摘要组合锁定模块版本及校验和，`MYGO_FILES` 锁定其余 3 个文件，Windows 另校验 `installer.nsh`。变更上游、补丁、安装脚本或应用组件时，先审核内容，再同步摘要、清单与权限。GPUI 使用固定版本的 Minisign 和上游差分工具。只在签名时使用更新私钥，临时密钥文件用完即删。
- macOS 的三个目标由 `owngoal-dev/xcodebuild-linux-action-arm64` 提供 iDroid 和 Xcode，工作流锁定两个仓库的提交及 Xcode 包摘要。`macos_build.py` 准备 Darwin 版工具并在挂载工作区内调用原有无凭据构建入口。退出时卸载工作区。
- macOS 签名任务只使用同一提交的 `cross_macos` 库与固定摘要的 rcodesign。`apple_signing.py` 在临时目录中处理 P12 和公证 API 密钥。按 tap 清单由内向外签名，逐架构检查身份、权限、时间戳及加固运行时，App 和 DMG 分别公证、装订。Linux 检查不覆盖 Gatekeeper，下载预览版后在 Mac 上用 `codesign`、`stapler` 和 `spctl` 验收。
- Windows 的 `windows_signing.py` 在签名机校验并安装 ssign / PKCS#11 0.1.13、Jsign 7.6 和 Temurin JRE 17.0.21+9。仅签名工具接收 `CERTUM_EMAIL`、`CERTUM_OTP`（长期 TOTP seed 或 otpauth URI）与可选 `CERTUM_CARD` / `CERTUM_CERT_SERIAL`（序列号优先）。NSIS 经本次签名任务的本机管道签署安装器与卸载器。所有签名要通过 `signtool verify /pa /all /tw`。
- ssign 是社区 SimplySign 客户端；CLI、PKCS#11 和 JRE 统一使用 x64，在 ARM64 runner 上通过 Windows 仿真运行。会话只保存在 RUNNER_TEMP 独立目录，不进入 stage、公共 cache、artifact 或诊断日志；always() cleanup 删除工具与会话。仅重复验证码登录失败可等待新 TOTP 周期有限重试，签名或时间戳失败不跳过。首次使用仍需真实 Certum 签名及两个架构的 Windows 安装验收。
- R2 配置只注入访问存储的 tap 步骤。构建机在检出产品前运行 `grant`，为当前目标的构建包和失败日志各生成一个 6 小时有效、仅可新建指定对象的 PUT 链接。链接须在日志中遮蔽，不经任务输出传递。构建和签名各自只输出目标对应的 SHA-256，`publish` 在公开前逐项核对签名任务输出。
- 伴随包在同一 `artifacts.json` 使用 `kind: companion`。`role` 须为非 `gui`/`cli` 的 kebab-case 标识符，格式限于平台允许集合（Windows `msix`/`zip`、Linux `deb`/`tar.gz`、macOS `zip`/`pkg`/`dmg`）。伴随包禁止声明 updater/deltas，沿用同次 stage 与不可变上传，并写入 `release-info.json` 对应 release 的 `companions` 数组。主程序 `downloads`、更新 feed、Homebrew 和 Scoop 各自使用主程序资产，无伴随包时省略 `companions`。
- 每个产品的 `artifacts.json` 必须包含 `buildSeq`，类型严格为整数（不能是布尔值、浮点数或字符串），范围 `1..99990000`，且等于 reservation；MyGO 原生 manifest 同样校验。GPUI/TinyMD feed 增加大小写固定的 `buildSeq` 字段；现有两种更新协议继续各自适配，未知协议明确拒绝。TinyMD 完整包与差分包都使用 Minisign trusted comment `version:<updateVersion> build:<buildSeq>`。签名机验签后原样发布，客户端校验版本及构建序号。
- 启用新调度前，先让两个产品源码具备上述 setup/build 契约；首次发布选择包含这些改动的完整源码 SHA，旧源码 SHA 不兼容新 workflow。TinyMD 首个迁移版本须提升 SemVer，让旧客户端先获得 buildSeq 更新能力；不要仅给历史 feed 补序号并继续引用没有 `build:<seq>` 绑定的旧签名。
- 应用内更新按各产品客户端协议支持同版本高 `buildSeq`，Scoop 版本使用 `displayVersion.buildSeq` 支持同版 rebuild。Homebrew Cask 继续只使用 `displayVersion`，同版 rebuild 虽更新 URL/hash，也可能不被 Homebrew 识别为新版；本次不调整 Homebrew 版本策略。
- 接入同类产品时登记 registry、在源码提交 setup/build/platforms/packages 契约实现，核对签名机的产物布局和权限，并配置映射的 secrets/variables；标准构建 workflow 与 Cask/Scoop 渲染器无需新分支；使用新更新协议需先扩展并审核 adapter。保留 stable rebuild 显式开关、不可变 build 路径、版本/序号单调规则与单产品串行锁。

## 发布边界

- 入口是 `.github/workflows/release.yml` 的手动 `workflow_dispatch`；未经明确发版要求，不触发它，也不直接运行 publisher、builder、源码 bootstrap 或 sync_cask 来做验证。
- 两个通道都只接受 tap 管理员在 `main` 上首次手动调度。产品 `source_branch` 默认 `main`。仅 preview 可指定 `vX.Y.Z`，此时从分支名确定版本，显式版本必须一致。stable 和 rebuild 只允许 `main`。先审核所选产品分支的源码和打包脚本，再将其最新提交的完整 40 位小写 SHA 填入 `source_ref`。分支移动后须重新核对提交。`release` 环境只允许 tap 的 `main` 分支，不放行同名标签。管理员发起前核对目标产品、提交和通道，无需额外人工审批。
- `publisher.py plan` 会预留版本并写 R2 状态，并非 dry-run；`build` 上传中间产物，`sign` 上传已签包，`publish` 推进公开索引，`sync_cask.py` 与部署 webhook 仅在 `stable` 通道执行（`preview` 不同步清单也不触发站点重建）。
- 保留按 product 串行且 `cancel-in-progress: false` 的锁；源码锁定完整 SHA；禁止 rerun 或复用 reservation，失败后必须新建 `workflow_dispatch` 发布任务。
- stable 发布也推进 preview feed，直接复用 `stable/` 路径的正式包、签名与 delta；已有更高版本或 buildSeq 的 preview 不回退，也不阻塞 stable 发布。preview 单独发布只推进 preview，可显式使用与 stable 相同的基础版本。失败的 stable 版本可在新任务中同版发布，使用新 buildSeq 与不可变路径；已成功的 stable 同版发布必须显式启用 rebuild。
- 私有桶中的中间产物放在 `stage/{prefix}/{run_id}/unsigned/{platform}-{arch}.tar`，已签包放在 `stage/{prefix}/{run_id}/{platform}-{arch}.zip`，只在同次运行的任务间交接。`cleanup` 在成功或失败后删除本次临时包。`plan` 清理同产品其他运行的残留包，兼顾旧路径 `{prefix}/runs/`。私有桶仅对 `stage/` 配置 1 天过期，覆盖清理任务未执行或失败的情况。
- 失败诊断日志保存在 `debug/{prefix}/{run_id}/{platform}-{arch}/private-build.log`，`debug/` 保留 3 天。`{prefix}/control.json` 长期保留。`prefix` 取自产品注册表，`cleanup` 和 `plan` 均不得删除日志、发布状态或其他产品的对象。
- 源码仓库负责原生编译。本仓库负责预留、封包、签名、生成 `artifacts.json`、上传、更新 feed、同步 Cask / Scoop 与通知重建。不要给某一产品另造平行发布链。
- TinyMD 正式版同步同时更新 `tinymd`、`tinymd-app` 与 `tinymd-cli`；`tinymd` 同时安装 App 和 CLI，与仅 App 的 `tinymd-app` 在所有平台互斥。macOS 下 `tinymd` 与仅 CLI 的 `tinymd-cli` 双向互斥，CLI 复用签名 DMG 中的 `TinyMD.app/Contents/Helpers/tinymd`，`tinymd` 从安装后的 App 链接 CLI；Linux 下 `tinymd` 安装 GUI 并依赖 `agili-app/tap/tinymd-cli`，两者可共存，GUI 通过 `tinymd-app` 启动。`tinymd-app` 与 `tinymd-cli` 在两个平台均可共存；Linux 仅使用 tar.gz 的 arm64/x86_64 资产，`tinymd` 只支持 GUI 与 CLI 的架构交集，无交集时保留为仅 macOS。
- Scoop 清单由 `scripts/release/sync_scoop.py` 从 stable 的 Windows exe 元数据生成到 `bucket/`，版本为 `displayVersion.buildSeq`，使同版 rebuild 仍可升级。TinyMD 提供 App+CLI、仅 App、仅 CLI 三个入口，主包只使用 GUI/CLI 架构交集，无可用架构时失败且不写半套清单；支持 arm64 与 x86_64（Scoop `64bit`）。Metrix.Bar 通过 URL `#/dl.7z` 解包 NSIS，不执行安装器，`pre_install` 清理 NSIS 残留 `$PLUGINSDIR`，`uninstaller.script` 仅在真实卸载（`$cmd -eq 'uninstall'`，排除 `scoop update`）且无运行进程检查通过后调用伴随包的 `deploy.ps1 -Action Remove` 清理已注册扩展，数据保留在应用默认 AppData 位置。
- stable 的 `sync_cask.py` 在隔离 checkout 中读取同一份最新 stable，同次提交 Cask 与 Scoop，沿用 fetch/regenerate/retry；preview 不同步。Scoop 不设置 checkver/autoupdate，URL/hash 只取发布元数据，许可证使用 Proprietary。官方清单 schema 与解包/钩子行为参考 https://github.com/ScoopInstaller/Scoop ，核对 commit `e6aa3b366bdee8ed138c1e0f7b85192ebdd35d0f` 的 `schema.json`、`lib/decompress.ps1`、`lib/install.ps1`、`libexec/scoop-uninstall.ps1` 与 `libexec/scoop-update.ps1`。
- 保留不可变 release 路径、签名与 updateVersion 绑定、状态及公开索引一致性；平台签名不能替代 payload / delta 验签。
- 公共 CI 不上传私有源码、私钥或编译缓存；依赖缓存仅允许固定 SHA 源码 setup 验证通过的公共目录，保留第三方 Action 的完整 SHA 锁定与 `uv.lock` 哈希锁文件（`setup-uv` 关闭公共缓存）。
- `.private-source/`、`.release-output/`、工具、缓存、报告与本地凭据按 `.gitignore` 排除，不写入日志或 Git。
- 本仓库提交与官网子模块指针更新是两个独立操作；不要在官网普通改动中顺带推进发布仓库指针。
