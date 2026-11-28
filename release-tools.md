# 发行与安装工具

构建：`python verify_vanilla_build.py`。发行包只包含当次登记的生成文件与明确列出的文档，不直接打包旧目录。

核验：`python release.py verify`。校验源文件、运行文件、元数据、ZIP 完整文件集合与 SHA-256。

先生成计划：

```powershell
python release.py plan --installed "C:/实际路径/mod/yongle_dadian" --launcher "C:/实际路径/mod/yongle_dadian.mod" --output install-plan.json
```

开发工程同步时增加 `--project-target "E:/开发工程"`。首次整理历史工具时增加 `--archive-legacy`，将带版本号的 install/finalize/audit 脚本原样保留到 tools/archive，今后不再运行。

执行：`python release.py install --plan install-plan.json --backups "E:/备份目录"`。

安装会重算计划；源文件、目标文件或 ZIP 变化时须重新生成计划。所有待覆盖／删除文件先备份，逐文件写入，失败回滚；备份内 plan.json 和 result.json 记录结果。不自动启动游戏或上传创意工坊；请在游戏关闭时安装。

release-manifest.json 记录运行文件、文档及开发源文件哈希。活动 Python 工具自动收集；固定资料及 assets 明确登记。新增非 Python 输入须补 project_names 的固定资料项。游戏文件优先通过 BuildContext.write 登记，直接写出的静态资源／报告须在 package_release 显式登记。未知文件阻止打包。

yongle_installation.json 是安装所有权记录，不含游戏逻辑，不进发行 ZIP。下次仅清理旧所有权记录中已不再发行的文件，以及旧／新 mirrors 差集。历史资源须命中 retired-assets.json 的路径与原始哈希；本地改动会停止。其他未知目标文件保留并列入计划。不递归清空目录；拒绝目录链接、越界、大小写重复和重复 ZIP 条目。

0.17.6 清理22个无引用的 resources/background_clothing_conf 图片；原件先备份，再逐个从安装与开发生成目录移除。未修改游戏脚本、存档字段或中英文正文。

已安装运行文件的本地改动会阻止覆盖；开发生成目录允许重新构建后的差异，以计划中记录的实际字节为准备份和同步。开发源码同步须从独立暂存目录执行，不能以同一目录同时作为发行源和目标。

从 0.17.8 起，release-manifest.json 的 native_inputs 记录构建实际读取的原版文件。路径相对游戏的 game 目录，哈希基于读取到的原始字节，stages 列出读取阶段。通过 Path.open、Path.read_text 和 Path.read_bytes 读取的原版文件都会登记。原版目录枚举本身不读取文件内容，因此不会产生哈希条目。

更新游戏前保留一份旧发行清单。游戏更新并完成构建后运行：

    python release.py compare-native previous-release-manifest.json release-manifest.json

added 和 removed 表示进入或离开构建输入集合的文件。changed 列出同路径的内容变更及前后指纹，可用 stages 区分镜像生成和本地化映射等用途。0.17.7 及以前的清单没有原版输入信息，0.17.8 是首个可比基线。
