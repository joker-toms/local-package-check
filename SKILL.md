---
name: 本地包盘点
description: 下载任何依赖包、运行时二进制、安装程序或工具包之前，先查本机有没有现成的。扫描已装版本与各平台缓存目录、下载夹，命中同版本就直接安装或解压复用（不联网），版本不符或确实没有才去下载；下载卡住时也先回头查缓存。用户说“先看看本机有没有”“别急着下载”“这个包是不是已经下过了”“下载卡住了”时使用。
---

# 本地包盘点（先查本机，再决定下载）

一句话：**下载之前先盘一遍本机，有同版本就直接用，别重下。**

## 什么时候用

- 要装依赖包、运行时二进制（Electron / Node / Python 便携包等）、安装程序、工具包之前。
- 下载卡住不动，想知道本机是不是早就有一份。
- 不确定机器上装过哪个版本，需要先看一眼。

## 怎么跑

```bash
# 只看本机有哪些包
python scripts/localpkg.py --name electron

# 带上想要的版本，直接给结论
python scripts/localpkg.py --name electron --version 45.7.0

# 加扫自定义目录（可重复给）
python scripts/localpkg.py --name electron --version 45.7.0 --roots "D:/packages" --roots "/srv/cache"

# 工具自检
python scripts/localpkg.py --selftest
```

## 扫哪些位置

存在才扫，不存在自动跳过：

| 平台 | 位置 |
| --- | --- |
| Windows | `%LOCALAPPDATA%\<包名>\Cache`、`%LOCALAPPDATA%\<包名>-cache`、`%LOCALAPPDATA%\Cache\<包名>`、`%APPDATA%\<包名>\Cache` |
| Linux | `$XDG_CACHE_HOME/<包名>`（缺省 `~/.cache/<包名>`） |
| macOS | `~/Library/Caches/<包名>`、`~/.cache/<包名>` |
| 公共 | `~/Downloads`、`~/下载`，以及 `--roots` 指定的目录 |

认的包类型：`.zip` `.7z` `.msi` `.exe` `.tgz` `.tar.gz` `.tar.xz` `.tar.bz2` `.whl` `.dmg` `.pkg` `.deb` `.rpm` `.appimage`。

## 三种结论怎么用

| 结论 | 含义 | 下一步 |
| --- | --- | --- |
| **直接装** | 本机已有同版本安装包 | 本地安装；压缩包可解到目标目录再补一个标记文件，不联网 |
| **版本不符** | 本机只有别的版本 | 去下目标版本，旧包按需清掉 |
| **没有** | 本机确实没有 | 正常下载 |

退出码：`0` 可以直接用（直接装 / 有），`1` 需要下载或自检不过，`2` 用法不对。

## 判定口径（避免误判）

- 只收文件名里带**包名**的包，不会把下载夹里别的东西当安装包。
- 版本号从文件名抽第一段 `x.y` 或 `x.y.z`，例如 `electron-v45.7.0-win32-x64.zip` → `45.7.0`。
- 同一个包有多份时优先取最大的那份（通常是完整包）。
- 只看文件，不认目录名。

## 一个真实例子

`node_modules` 被清空后 `npm install`，Electron 的二进制在首次 `require` 时才下载，卡在「Downloading Electron binary...」不动。此时跑：

```
python localpkg.py --name electron --version 45.7.0
→ 找到 2 个：45.7.0  151.2 MB  …/electron/Cache/<hash>/electron-v45.7.0-win32-x64.zip
→ 结论：直接装（本机已有同版本安装包，不联网）
```

把缓存里的压缩包解到 `node_modules/electron/dist`，写 `path.txt`（内容 `electron.exe`），`electron --version` 直接可用——省掉一次卡死的下载。

## 边界

- 不是包管理器替代品：它只回答「本机有没有、哪个版本」，装不装、装哪去由人决定。
- 只读不写：不删除、不移动任何已有文件。
- 认不出的命名规则就扩 `--roots` 手工指路，不要靠猜。
- 缓存里可能有损坏的包：命中的是「有这份文件」，不是「这份文件一定完整」。
