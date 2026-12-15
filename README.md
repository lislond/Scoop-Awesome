# awesome

适用于 Windows 的 Scoop bucket，自动跟踪下列项目的 GitHub 稳定版。

| Scoop 包名 | 上游项目 | Windows 架构 | 安装方式 |
| --- | --- | --- | --- |
| `arke` | [Arke](https://github.com/Koimsurai/Arke) | x64、ARM64 | 便携 EXE |
| `argus` | [Argus](https://github.com/Ray-lea/Argus) | x64、ARM64 | 便携 EXE |
| `flectar-mail` | [Flectar Mail](https://github.com/flectar/mail) | x64、ARM64 | 便携 ZIP |
| `misterdownloadmanager` | [Mister Download Manager](https://github.com/anefzaoui/misterdownloadmanager) | x64、ARM64、x86 | 便携 ZIP，保留 `data` 目录 |
| `nekodrop` | [NekoDrop](https://github.com/zheznanohana/nekodrop) | x64 | 官方交互安装器，需管理员批准以安装驱动 |

## 添加与安装

```powershell
scoop bucket add awesome https://github.com/lislond/Scoop-Awesome.git
scoop install awesome/arke
scoop install awesome/argus
scoop install awesome/flectar-mail
scoop install awesome/misterdownloadmanager
scoop install awesome/nekodrop
```

先运行 `scoop update` 同步清单，再用例如 `scoop update arke` 更新本机已安装的软件。

## 发布与维护

GitHub Actions 每天北京时间 00:23 检查上游稳定版，更新清单并提交。也可以在 Actions 页面点击 **Run workflow**，或运行 `python scripts/update.py`。

Flectar Mail 首次收录 `0.1.0-beta.1`，上游发布符合版本格式的稳定版后将自动更新。

新增软件时，在 `bucket/` 中创建带下载地址和 SHA-256 的 Scoop 清单。该文件的 `checkver` 与 `autoupdate` 配置用于后续自动更新。

推送清单到 GitHub 后，运行 `scoop update` 同步本机的 bucket 清单。
