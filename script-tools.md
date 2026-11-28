# 公共脚本工具

这些工具只服务于构建，不增加游戏事件、变量或轮询。

| 模块 | 职责 |
|---|---|
| script_blocks.py | 块枚举、唯一块查找、显式递归首个查找、标量及声明前缀读取 |
| script_patch.py | 带来源、阶段和命中约束的固定／正则／块内替换，以及可选字段条件插入 |
| script_sources.py | 按明确传入的来源目录枚举文件，公共发行仍只取原版 |

公共工具不得导入业务模块。业务模块可导入工具；仓库、骑士和军队规则留在原来的业务模块中。

## 补丁

```python
patch = PatchContext('events/yongle_world_events.txt', 'persuasion.confirmation')
text = patch.replace(text, old, new, expected=2)
text = patch.once(text, old_single, new_single)
text = patch.replace_in_block(text, 'event_id', old, new, expected=1)
```

- expected是模板契约，不是对当前文本计算出来的值。命中数量变化时先核对模板和语义，再调整约束。
- 部分替换必须显式提供count，且总命中数量仍要满足expected。军事GUI使用唯一window块内的唯一锚点。
- replace_regex支持编译模式、回调和标志。它先检查总数，再执行回调；expected=0只用于明确要求某模式不存在的文件分支。
- replace_block按唯一块替换，可只改块体；gate_fields用于原字段为零或一份的条件插入。重复原字段会失败。
- 普通格式转换、比较时的规范化及本地化键协议映射使用单独白名单；不要通过增加白名单项来掩盖结构补丁错误。

## 解析

- blocks(text)：当前层的具名块，支持内联、注释、引号转义和?=；保留原文坐标。
- block/body：当前层要求唯一块。缺失和重复都有来源、阶段提示。
- first_block：显式保留旧构建首次递归查找语义。新补丁优先使用唯一目标。
- scalar_fields/top_scalar：只读取当前层，避开嵌套覆盖和消息里的字段。
- declaration_prefix：识别scripted_effect等声明前缀。业务层据此排除非事件定义。

这是结构扫描器，不是完整CK3语法或作用域验证器。它保留对原版不完整块的容忍；原版括号净差仍由构建单独报告，运行效果仍需引擎日志验证。

## 验证

```text
python -m unittest test_script_tools
python verify_vanilla_build.py
python audit_tools_refactor_0_17_3.py
```

check_script_tools随正常构建运行，禁止业务模块绕道导入公共工具，禁止未经批准的裸文本补丁。40项工具用例覆盖命中漂移、回调前失败、内联与可选块、注释、转义、声明前缀和源坐标；原有领域检查继续运行。
