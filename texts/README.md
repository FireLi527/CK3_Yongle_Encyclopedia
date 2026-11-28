# 永乐大典文案目录

按功能打开简中或英文文件查找游戏内的文字。每个文件内仍按决议和事件流程分组，注释标有对应事件。

- **军事考察的现场事件**可直接编辑 [标题、正文与选项](military-encounters.json)。条目以事件号排列，`zh` 是简中，`en` 是英文。选项按游戏顺序排列，标点写在选项里，正文用 `\n\n` 分段。
- **其他文案**在下表对应的「修改」文件中维护。先在查阅文件里找原句或本地化键，再在 `zh` 或 `en` 中登记要替换的键和值。已自定义的文案已迁入这些文件。
- **发布后的本地化文件**由构建生成。改完源文件后沿用 [构建与安装流程](../release-tools.md)。本地化键的发布映射由构建维护。

| 功能 | 查阅 | 编辑 |
| --- | --- | --- |
| 大典、翻阅与形态 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_book_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_book_l_english.yml) | [修改](overrides/book.json) |
| 宝物收录、考订与编撰 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_treasure_research_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_treasure_research_l_english.yml) | [修改](overrides/treasure_research.json) |
| 自动编撰与囚犯管理 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_automation_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_automation_l_english.yml) | [修改](overrides/automation.json) |
| 军事考察、安排与结果 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_military_activity_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_military_activity_l_english.yml) | [修改](overrides/military_activity.json) |
| 军事考察现场事件 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_military_encounters_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_military_encounters_l_english.yml) | [修改](overrides/military_encounters.json) |
| 兵种篇、条目与地形修正 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_military_catalogue_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_military_catalogue_l_english.yml) | [修改](overrides/military_catalogue.json) |
| 画中世界、人物卷与说服入画 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_painted_world_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_painted_world_l_english.yml) | [修改](overrides/painted_world.json) |
| 画中军与画中骑士 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_painted_army_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_painted_army_l_english.yml) | [修改](overrides/painted_army.json) |
| 画中世界修正显示模板 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_modifier_display_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_modifier_display_l_english.yml) | [修改](overrides/modifier_display.json) |
| 调试与旧版兼容 | [查阅简中](../yongle_dadian/localization/simp_chinese/yongle_maintenance_l_simp_chinese.yml) · [英文](../yongle_dadian/localization/english/yongle_maintenance_l_english.yml) | [修改](overrides/maintenance.json) |

通用成功率提示由 [军事考察生成器](../military_study_events.py) 按程度生成。奖励数值和触发条件在 [现场事件规则](../military_study_encounter_catalogue.py) 中维护。

旧版根目录的两份 override JSON 已迁移，新版从本目录加载覆盖文本。
