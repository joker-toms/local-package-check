# 本地包盘点（local-package-check）

下载之前先查本机：**有同版本就用，别重下。**

一个小脚本解决一个很常见的麻烦——要装依赖或运行时二进制时，下载卡住半天，而本机缓存里其实早就躺着同一个版本。

## 用法

```bash
python scripts/localpkg.py --name electron --version 45.7.0
```

结论三档：

- **直接装** — 本机已有同版本，本地安装或解压复用，不联网
- **版本不符** — 本机只有别的版本，去下目标版本
- **没有** — 本机确实没有，正常下载

退出码 `0` = 可以直接用；`1` = 需要下载或自检不过；`2` = 用法不对。

## 扫什么

跨平台，存在才扫：

- Windows：`%LOCALAPPDATA%\<包名>\Cache`、`%LOCALAPPDATA%\<包名>-cache`、`%LOCALAPPDATA%\Cache\<包名>`、`%APPDATA%\<包名>\Cache`
- Linux：`$XDG_CACHE_HOME/<包名>`（缺省 `~/.cache/<包名>`）
- macOS：`~/Library/Caches/<包名>`、`~/.cache/<包名>`
- 公共：`~/Downloads`、`~/下载`，以及 `--roots` 指定的目录（可重复）

只收文件名里带包名的安装包 / 压缩包（`.zip` `.7z` `.msi` `.exe` `.tgz` `.tar.*` `.whl` `.dmg` `.pkg` `.deb` `.rpm` `.appimage`），版本号从文件名抽第一段 `x.y[.z]`；同一个包有多份时优先取最大那份。

## 自检

```bash
python scripts/localpkg.py --selftest
```

8 条用例覆盖：同版本命中、版本不符、没有包、不指定版本、不相干包不收。

## 真实场景

`node_modules` 被清空后 `npm install`，Electron 二进制在首次 `require` 时才下载，卡在「Downloading Electron binary...」。跑这个脚本立刻认出本机缓存里的 `electron-v45.7.0-win32-x64.zip`（151 MB），解压到 `node_modules/electron/dist`、写 `path.txt`，`electron --version` 正常报 v45.7.0——省掉一次卡住的下载。

## 边界

只读不写，不删不移任何已有文件；只回答「本机有没有、哪个版本」，装不装由人决定。缓存里可能有损坏的包，命中的是「有这份文件」，不是「这份文件一定完整」。

依赖：Python 3.8+，零第三方库，Windows / Linux / macOS 通用。
