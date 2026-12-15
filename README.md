# awesome

适用于 Windows 的 Scoop bucket，跟踪下列项目的 GitHub 稳定版。

| Scoop 包名 | 上游项目 | Windows 架构 | 安装方式 |
| --- | --- | --- | --- |
| `arke` | [Arke](https://github.com/Koimsurai/Arke) | x64、ARM64 | 便携 EXE |
| `argus` | [Argus](https://github.com/Ray-lea/Argus) | x64、ARM64 | 便携 EXE |
| `misterdownloadmanager` | [Mister Download Manager](https://github.com/anefzaoui/misterdownloadmanager) | x64、ARM64、x86 | 便携 ZIP，保留 `data` 目录 |
| `nekodrop` | [NekoDrop](https://github.com/zheznanohana/nekodrop) | x64 | 官方交互安装器，需管理员批准以安装驱动 |

## 添加与安装

将 `YOUR_GITHUB_USER` 替换为仓库所有者的 GitHub 用户名。首次使用前，确认仓库的 **Actions → Update Scoop manifests** 已成功运行。

```powershell
scoop bucket add awesome https://github.com/YOUR_GITHUB_USER/awesome.git
scoop install awesome/arke
scoop install awesome/argus
scoop install awesome/misterdownloadmanager
scoop install awesome/nekodrop
```

先运行 `scoop update` 同步清单，再用例如 `scoop update arke` 更新本机已安装的软件。

## 发布与维护

若本机使用 GitHub CLI，在仓库根目录登录 GitHub 后运行以下命令创建公开仓库并推送。

```powershell
git init -b main
git add -- .github README.md bucket packages scripts
git commit -m "Initialize awesome Scoop bucket"
gh auth login
gh repo create awesome --public --source . --remote origin --push
```

首次推送会触发更新流程，之后每四小时检查一次，也可以在 Actions 页面点击 **Run workflow** 手动检查。流程读取各上游标记为 Latest 的正式版本，从对应发布资产获取 SHA-256，再提交生成的 Scoop 清单。遇到缺失资产、缺失校验值或同一下载地址的校验值发生变化时，流程会在日志中指出受影响的软件。

新增或修改软件时编辑 `packages/` 内的模板。`bucket/` 内是自动生成并供 Scoop 使用的清单。
