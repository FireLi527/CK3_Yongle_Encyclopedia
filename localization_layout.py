"""Keep localization beside its event/option instead of dict insertion order."""

from military_studies import CATEGORIES as MILITARY_CATEGORIES, UNITS as MILITARY_UNITS
from military_recruitment import INNOVATION_TOOLTIP_UNITS
from military_study_events import EVENTS as MILITARY_ENCOUNTERS, FIELDWORK_MODIFIERS, FUNDING as MILITARY_FUNDING, PARTICIPANT_FLAVOR_EVENTS


TERRAIN_LOCALIZATION = '@military_study_terrain'


# Each group is (editor-facing comment, space-separated localization keys).
# Shared keys are written once; later events name them in a nearby comment.
LAYOUT = [
    ('00｜宝物名称与说明', [
        ('宝物本体', 'yongle_name yongle_desc yongle_empty_modifier'),
    ]),
    ('01｜决议：获得大典', [
        ('决议名称、说明与悬停提示', 'yongle_obtain_decision yongle_obtain_decision_desc yongle_obtain_decision_tooltip'),
        ('确认按钮与获得提示', 'yongle_obtain_decision_confirm yongle_obtained_tt'),
        ('获得事件 yongle.0002：次日呈上新典，标题与正文', 'yongle.0002.t yongle.0002.desc'),
        ('获得事件的唯一确认选项；不再额外发放宝物', 'yongle.0002.a'),
    ]),
    ('02｜决议：翻看大典；查阅事件 yongle.0001', [
        ('决议入口', 'yongle_manage_decision yongle_manage_decision_desc yongle_manage_decision_tooltip yongle_manage_decision_confirm'),
        ('事件标题、正文与收录列表', 'yongle.0001.t yongle.0001.desc yongle_view_count yongle_catalogue_modifiers'),
        ('选项：关闭；也供编录中断事件共用', 'yongle_close'),
    ]),
    ('02A｜翻阅菜单与宝物名录（yongle_catalogue.0001 / 0002）', [
        ('宝物卷：标题、正文与名录入口', 'yongle_catalogue_menu_title yongle_catalogue_menu_desc yongle_catalogue_treasures'),
        ('选择品阶事件：标题、正文与四卷选项', 'yongle_catalogue_rarity_title yongle_catalogue_rarity_desc yongle_catalogue_common yongle_catalogue_masterwork yongle_catalogue_famed yongle_catalogue_illustrious'),
        ('返回选项；关闭沿用阶段02的 yongle_close', 'yongle_catalogue_back'),
        ('各卷标题（yongle_catalogue.0010—0013）', 'yongle_catalogue_common_title yongle_catalogue_masterwork_title yongle_catalogue_famed_title yongle_catalogue_illustrious_title'),
        ('名录正文与空卷提示', 'yongle_catalogue_list_desc yongle_catalogue_empty'),
        ('销毁前保存的资料副本：名称、说明；副本不属于玩家且不可装备', 'yongle_catalogue_snapshot_name yongle_catalogue_snapshot_desc yongle_archive_keeper_name'),
        ('资料库保管标记；不在百科或设计器显示', 'trait_yongle_archive_keeper_trait trait_yongle_archive_keeper_trait_desc'),
        ('入典宝物保持原图；封存后不可装备', 'yongle_catalogue_read_only_tt'),
        ('宝物持有者显示：仓库为《永乐大典》；其他人物沿用原名', 'yongle_holder_unknown yongle_holder_normal'),
    ]),
    ('02B｜军事文化考察与兵种篇', [
        ('决议与兵种选择', 'yongle_maa_decision yongle_maa_decision_desc yongle_maa_decision_tooltip yongle_maa_decision_confirm yongle_maa_has_eligible_unit_tt yongle_maa_choose_desc yongle_maa_own_browse yongle_maa_own_browse_desc yongle_maa_own_browse_empty yongle_maa_pick_unit_desc ' + ' '.join(
            f'yongle_maa_pick_{category}' for category in MILITARY_CATEGORIES
        )),
        ('活动、意图与现场阶段', 'activity_yongle_military_study activity_yongle_military_study_desc activity_yongle_military_study_selection_tooltip activity_yongle_military_study_host_desc activity_yongle_military_study_guest_desc activity_yongle_military_study_province_desc activity_yongle_military_study_conclusion_desc yongle_maa_study_intent yongle_maa_study_intent_desc yongle_maa_fieldwork yongle_maa_fieldwork_desc'),
        ('抵达事件', 'yongle_maa_arrival yongle_maa_arrival_desc yongle_maa_arrival_continue'),
        ('旅行名称与活动规划提示', 'TRAVEL_NAME_FOR_activity_yongle_military_study activity_yongle_military_study_host_an_a activity_yongle_military_study_destination_selection activity_yongle_military_study_predicted_cost activity_yongle_military_study_guest_help_text'),
        ('军事参考请求、回复与许可', 'yongle_maa_reference_browse yongle_maa_reference_browse_desc yongle_maa_reference_browse_empty yongle_maa_reference_pick_desc yongle_maa_reference_controls_capital yongle_maa_reference_title yongle_maa_reference_desc yongle_maa_send_reference_1 yongle_maa_send_reference_2 yongle_maa_send_reference_3 yongle_maa_send_reference_4 yongle_maa_send_reference_before yongle_maa_send_reference_after yongle_maa_reference_reply_opening yongle_maa_reference_accepted yongle_maa_reference_declined yongle_maa_use_permission yongle_maa_release_permission yongle_maa_keep_permission yongle_maa_reference_received yongle_maa_reference_waiting yongle_maa_reference_permission_ready yongle_maa_valid_selection_tt'),
        ('考察安排、成功率与操练修正', 'yongle_maa_program yongle_maa_live_success_chance yongle_maa_chance_base yongle_maa_chance_encounters ' + ' '.join(
            f'yongle_maa_{option}{suffix}' for option, *_ in MILITARY_FUNDING for suffix in ('', '_desc')
        )),
        ('现场事件修正', ' '.join(f'yongle_maa_{key}' for key in FIELDWORK_MODIFIERS) + ' yongle_maa_trained_together'),
        ('现场事件 34 试阵结果', 'yongle_maa_knight_trial_success yongle_maa_knight_trial_failure'),
        *((f'现场事件 {number}', ' '.join(
            (f'yongle_maa_encounter_{number}_title', f'yongle_maa_encounter_{number}_desc',
             *((f'yongle_maa_encounter_{number}_participant_desc',) if number in PARTICIPANT_FLAVOR_EVENTS else ()),
             *(f'yongle_maa_encounter_{number}_{index}{suffix}'
               for index in range(1, len(options) + 1) for suffix in ('', '_tt')))
        )) for number, options in MILITARY_ENCOUNTERS),
        ('考察成功事件与人物修正', 'yongle_maa_result_2 yongle_maa_success_scene yongle_maa_success_continue yongle_maa_result_2_desc yongle_maa_field_studies'),
        ('考察失败事件与人物修正', 'yongle_maa_result_3 yongle_maa_failure_scene yongle_maa_failure_continue yongle_maa_result_3_desc yongle_maa_partial_notes'),
        ('选择地形与收尾记录', 'yongle_maa_terrain_title yongle_maa_terrain_desc yongle_maa_terrain_log_title yongle_maa_terrain_log'),
        ('原版地形选项及修正', TERRAIN_LOCALIZATION),
        ('活动日志与收尾效果', 'yongle_maa_success_log_title yongle_maa_success_log yongle_maa_failure_log_title yongle_maa_failure_log yongle_maa_recorded_tt yongle_maa_recruitment_available_tt yongle_maa_existing_studies_tt'),
        ('文化革新招募提示', ' '.join(f'yongle_maa_innovation_recruits_{unit}' for unit in INNOVATION_TOOLTIP_UNITS)),
        ('大典入口、分类统计与兵种修正', 'yongle_maa_records yongle_maa_records_title yongle_maa_records_desc yongle_maa_no_contribution'),
        *((chinese, ' '.join([
            f'yongle_maa_{unit}_{field}'
            for unit, unit_category, *_ in MILITARY_UNITS if unit_category == category
            for field in ('name', 'detail', 'contribution', 'contribution_text', 'rank_text', 'third_reward', 'third_reward_text', 'third_unlocked')
        ])) for category, (chinese, _) in MILITARY_CATEGORIES.items()),
    ]),
    ('03｜决议：改为随身宝物', [
        ('决议入口', 'yongle_to_personal_decision yongle_to_personal_decision_desc yongle_to_personal_decision_tooltip'),
        ('确认按钮与完成提示', 'yongle_to_personal_decision_confirm yongle_to_personal_decision_done'),
        ('查阅页位置：随身形态', 'yongle_form_personal_location'),
    ]),
    ('04｜决议：改为宫廷书籍', [
        ('决议入口', 'yongle_to_court_decision yongle_to_court_decision_desc yongle_to_court_decision_tooltip'),
        ('确认按钮与完成提示', 'yongle_to_court_decision_confirm yongle_to_court_decision_done'),
        ('查阅页位置：宫廷形态', 'yongle_form_court_location'),
        ('大典专用宝物类型', 'artifact_yongle_personal_book artifact_yongle_court_book artifact_yongle_estate_book artifact_type_yongle_personal_book artifact_type_yongle_court_book artifact_type_yongle_estate_book yongle_personal_book yongle_court_book yongle_estate_book'),
        ('商馆书库形态', 'yongle_to_estate_decision yongle_to_estate_decision_desc yongle_to_estate_decision_tooltip yongle_to_estate_decision_confirm yongle_to_estate_decision_done yongle_form_estate_location'),
    ]),
    ('05｜决议：选择要收录的宝物', [
        ('决议入口', 'yongle_feed_decision yongle_feed_decision_desc yongle_feed_decision_tooltip'),
        ('确认按钮与受理提示', 'yongle_feed_decision_confirm yongle_request_desc'),
        ('没有可选宝物时的引擎提示', 'yongle_feed_decision_no_item_selected'),
    ]),
    ('05A｜决议：自动编撰；只接手由自动模式创建的任务', [
        ('决议入口与设置按钮', 'yongle_auto_decision yongle_auto_decision_desc yongle_auto_decision_tooltip yongle_auto_decision_confirm'),
        ('决议效果与实际要求', 'yongle_auto_settings_effect yongle_auto_requires_book'),
        ('设置事件 yongle_auto.0001 / 0005：标题与正文', 'yongle_auto_settings_title yongle_auto_settings_desc yongle_auto_back_artifact'),
        ('品阶上限 yongle_auto.0007：入口、标题与正文', 'yongle_auto_rarity_open yongle_auto_rarity_title yongle_auto_rarity_desc yongle_auto_rarity_unset'),
        ('选项：允许的最高品阶，包含全部更低品阶', 'yongle_auto_allow_common yongle_auto_allow_masterwork yongle_auto_allow_famed yongle_auto_allow_illustrious'),
        ('选项：开始或停止宝物自动编撰', 'yongle_auto_start yongle_auto_stop'),
        ('宝物与人物共用的消息状态', 'yongle_auto_artifact_notices yongle_auto_notices_on yongle_auto_notices_off'),
        ('选择编撰者 yongle_auto.0006：入口、标题与正文', 'yongle_auto_threshold_open yongle_auto_threshold_title yongle_auto_threshold_desc'),
        ('编撰者选项', 'yongle_auto_threshold_always_self yongle_auto_threshold_200 yongle_auto_threshold_100 yongle_auto_threshold_80 yongle_auto_threshold_60 yongle_auto_threshold_40 yongle_auto_threshold_disable'),
        ('编撰者状态', 'yongle_auto_threshold_status_set yongle_auto_threshold_status_off'),
        ('设置状态：停止 / 四档上限', 'yongle_auto_status_off yongle_auto_status_common yongle_auto_status_masterwork yongle_auto_status_famed yongle_auto_status_illustrious'),
        ('接单进度：自动进行中 / 等待手动结束 / 休整 / 无合适宝物 / 待接单', 'yongle_auto_progress_working yongle_auto_progress_manual yongle_auto_progress_cooldown yongle_auto_progress_no_artifact yongle_auto_progress_ready'),
        ('自动完稿后的30天间隔：只限制自动接单，不限制手动', 'yongle_auto_interval_none yongle_auto_interval_date'),
        ('资金不足事件 yongle_auto.0003：关闭自动，不会自行恢复', 'yongle_auto_no_funds_title yongle_auto_no_funds_desc'),
        ('资金不足事件的唯一确认选项', 'yongle_auto_no_funds_confirm'),
        ('每次付款后的成功消息：不是弹窗事件', 'yongle_auto_success_title yongle_auto_success_desc'),
        ('每次付款后的失败消息：不是弹窗事件', 'yongle_auto_failure_title yongle_auto_failure_desc'),
        ('开始考订的右侧通知：付款后发送，头像为帮助者；标题也供亲自考订共用', 'yongle_research_started_title yongle_helper_started_desc'),
    ]),
    ('06｜摧毁宝物互动：普通拆毁 / 收录', [
        ('处理方式标题', 'yongle_destroy_heading'),
        ('选项：普通拆毁', 'yongle_normal_destroy yongle_normal_destroy_desc'),
        ('选项：收入大典', 'yongle_feed_selected yongle_feed_selected_desc'),
    ]),
    ('07｜开卷：选择亲自考订或找人（yongle_research.0010）', [
        ('事件标题与正文', 'yongle_research_start_title yongle_research_start_desc'),
        ('选项：亲自考订；等待提示', 'yongle_research_self yongle_research_week_tt'),
        ('亲自开始考订的右侧通知；标题沿用阶段05A，头像为玩家本人', 'yongle_self_started_desc'),
        ('选项：寻找帮助者；自行失败时也使用此选项', 'yongle_research_seek_help'),
        ('选项：改日再议；首次联系、第二次经费商谈及成功后共用', 'yongle_research_cancel'),
        ('学识挑战结果提示：玩家与帮助者共用', 'yongle_research_success_chance yongle_research_failure_chance'),
    ]),
    ('08｜亲自考订成功（yongle_research.0011）', [
        ('事件标题与正文', 'yongle_research_success_title yongle_research_success_desc'),
        ('选项：开始编撰；帮助者考订成功也使用此按钮', 'yongle_compile_begin'),
        ('亲自编撰选项的修正预览；点击后立即获得', 'yongle_self_burden_tt'),
    ]),
    ('09｜亲自考订失败（yongle_research.0012）', [
        ('事件标题与正文', 'yongle_research_failure_title yongle_research_failure_desc'),
        ('选项一沿用：yongle_research_seek_help（见阶段07）', ''),
        ('选项二：搁置；寻访菜单也使用此按钮', 'yongle_research_abandon yongle_month_cooldown_tt'),
    ]),
    ('10｜寻访：宫廷 / 外地（yongle_research.0020）', [
        ('事件标题与按人选情况显示的正文', 'yongle_research_help_title yongle_research_local_rumour yongle_research_remote_rumour'),
        ('选项：询问宫廷', 'yongle_research_visit_court'),
        ('选项：写信给外地', 'yongle_research_write_abroad'),
        ('搁置选项沿用：yongle_research_abandon（见阶段09）', ''),
    ]),
    ('11｜选人：三个人与返回（yongle_research.0021 / .0022）', [
        ('事件标题与正文', 'yongle_research_choose_title yongle_research_choose_desc'),
        ('选项一：第一位人选', 'yongle_research_choose_1'),
        ('选项二：第二位人选', 'yongle_research_choose_2'),
        ('选项三：第三位人选', 'yongle_research_choose_3'),
        ('选项四：返回寻访菜单', 'yongle_research_back'),
    ]),
    ('12｜首次联系宫廷人选（yongle_research.0001）', [
        ('事件标题与正文；第二次经费商谈也沿用此标题', 'yongle_research_court_title yongle_research_court_desc'),
        ('选项：第一次付20金币；付款后再判断挑战', 'yongle_research_pay'),
        ('取消选项沿用：yongle_research_cancel（见阶段07）', ''),
    ]),
    ('13｜首次联系外地人选（yongle_research.0002）', [
        ('普通人物事件；正文描述写信', 'yongle_research_letter_opening yongle_research_letter_desc'),
        ('选项沿用：yongle_research_pay / yongle_research_cancel（见阶段12 / 07）', ''),
    ]),
    ('14｜帮助者第一次失败（yongle_research.0032）', [
        ('事件标题与正文', 'yongle_helper_failure_title yongle_helper_failure_desc'),
        ('选项一：要求解释；两天后进入第二次经费商谈，不立即付款', 'yongle_helper_retry'),
        ('选项二：换人', 'yongle_helper_replace'),
    ]),
    ('15｜商谈：第二次追加经费（yongle_research.0004）', [
        ('标题沿用 yongle_research_court_title；以下为本事件正文', 'yongle_helper_retry_desc'),
        ('选项一：独立的第二次付款回复，先付20金币再挑战', 'yongle_helper_second_payment'),
        ('选项二沿用：yongle_research_cancel（见阶段07）', ''),
    ]),
    ('16｜同一帮助者第二次失败（yongle_research.0033）', [
        ('独立的事件标题与正文', 'yongle_helper_second_failure_title yongle_helper_second_failure_desc'),
        ('选项一：继续用此人，基准压力+30；两天后进入最后一次商谈', 'yongle_helper_keep_last'),
        ('选项二：换人，基准压力+10；压力均受原版修正影响', 'yongle_helper_replace_second'),
    ]),
    ('17｜商谈：第三次、最后一次追加经费（yongle_research.0005）', [
        ('事件标题与正文', 'yongle_helper_last_request_title yongle_helper_last_request_desc'),
        ('选项一：独立的最后付款回复，先付20金币再挑战', 'yongle_helper_last_payment'),
        ('选项二沿用：yongle_helper_replace_second（见阶段16，换人压力+10）', ''),
    ]),
    ('18｜同一帮助者第三次失败：终止编录（yongle_research.0034）', [
        ('事件标题与正文', 'yongle_helper_final_failure_title yongle_helper_final_failure_desc'),
        ('唯一选项：结束编录、休整一个月，保留原物', 'yongle_helper_wretch'),
        ('惩罚名称：玩家对该人好感-50，并提供抓捕理由', 'yongle_failed_compilation_opinion'),
    ]),
    ('19｜帮助者考订成功：任一次通过均进入此处（yongle_research.0031）', [
        ('事件标题与正文', 'yongle_helper_success_title yongle_helper_success_desc'),
        ('开始编撰沿用 yongle_compile_begin（见阶段08），不再付费', ''),
        ('帮助者开始编撰时的修正预览；修正给帮助者', 'yongle_helper_burden_tt'),
        ('取消沿用 yongle_research_cancel（见阶段07）', ''),
    ]),
    ('19A｜开始编撰的右侧消息；头像为实际编撰者', [
        ('手动与自动共用的开工通知；不是弹窗事件', 'yongle_compile_started_title yongle_compile_started_desc'),
    ]),
    ('20｜编撰完稿（yongle_research.0041）', [
        ('事件标题与正文', 'yongle_compile_done_title yongle_compile_done_desc'),
        ('选项：收下成果；完稿时已收录，不再添加修正', 'yongle_research_done'),
        ('完稿选项的修正移除预览；实际完稿时已移除', 'yongle_compiler_burden_tt'),
        ('入典通知', 'yongle_fed_title yongle_fed_desc'),
        ('编撰者负面修正的名称与说明', 'yongle_scholarly_exhaustion yongle_scholarly_exhaustion_desc'),
    ]),
    ('21｜编录中断（yongle_research.0013）', [
        ('宝物、人手或资格发生变化', 'yongle_research_interrupted_title yongle_research_interrupted_desc'),
        ('关闭选项沿用：yongle_close（见阶段02）', ''),
    ]),
    ('22｜寻访完毕仍无人可解（yongle_research.0003）', [
        ('事件标题与正文开头', 'yongle_research_fail_title yongle_research_fail_intro'),
        ('条件正文：家族 / 宗族 / 宗教', 'yongle_hint_house yongle_hint_dynasty yongle_hint_religion'),
        ('条件正文：原版特殊宝物', 'yongle_hint_papal yongle_hint_reichskrone yongle_hint_byzantine yongle_hint_iranian'),
        ('正文结尾', 'yongle_research_fail_footer'),
        ('选项一：查看原物条件；选项二：留待日后', 'yongle_research_requirements yongle_research_find_someone'),
    ]),
    ('23｜决议状态：日期与可用条件（不属于事件正文）', [
        ('预计完稿 / 下一步消息 / 休整结束日期', 'yongle_compile_date_tt yongle_research_date_tt yongle_cooldown_date_tt'),
        ('没有日期时的状态文字；none有意留空', 'yongle_availability_none yongle_availability_pending yongle_availability_legacy'),
        ('可用条件提示', 'yongle_not_busy_tt yongle_not_cooling_tt'),
    ]),
    ('24｜DEBUG：强制抹除决议', [
        ('决议入口', 'yongle_debug_erase_artifact_decision yongle_debug_erase_artifact_decision_desc yongle_debug_erase_artifact_decision_tooltip'),
        ('确认按钮与无物品提示', 'yongle_debug_erase_artifact_decision_confirm yongle_debug_erase_artifact_decision_no_item_selected'),
    ]),
    ('25｜DEBUG：最终确认事件（yongle_debug.0001）', [
        ('事件标题与正文', 'yongle_debug_erase_title yongle_debug_erase_desc'),
        ('选项一：永久抹除', 'yongle_debug_erase_confirm'),
        ('选项二：取消', 'yongle_debug_erase_cancel'),
        ('完成提示', 'yongle_debug_erased_tt'),
    ]),
    ('99｜旧版兼容文本：当前流程不显示，保留键值', [
        ('旧帮助者完成选项 / 旧名单翻页 / 重选 / 第四人', 'yongle_helper_done yongle_research_more yongle_research_restart yongle_research_choose_4'),
    ]),
]


LOCALIZATION_GROUPS = {
    'book': '大典、翻阅与形态',
    'treasure_research': '宝物收录、考订与编撰',
    'automation': '自动编撰与囚犯管理',
    'military_activity': '军事考察、安排与结果',
    'military_encounters': '军事考察现场事件',
    'military_catalogue': '兵种篇、条目与地形修正',
    'painted_world': '画中世界、人物卷与说服入画',
    'painted_army': '画中军与画中骑士',
    'modifier_display': '画中世界修正显示模板',
    'maintenance': '调试与旧版兼容',
}


def localization_group(heading, comment):
    section = heading.split('｜', 1)[0]
    if section == '02B':
        if comment.startswith('现场事件 '):
            return 'military_encounters'
        if comment == TERRAIN_LOCALIZATION or comment in MILITARY_CARD_GROUPS:
            return 'military_catalogue'
        return 'military_activity'
    if section in ('00', '01', '02', '02A', '03', '04'):
        return 'book'
    if section in ('05A', '29'):
        return 'automation'
    if section in ('30', '33'):
        return 'painted_world'
    if section in ('31', '32'):
        return 'painted_army'
    if section == '98':
        return 'modifier_display'
    if section in ('24', '25', '26', '99'):
        return 'maintenance'
    if section in ('05', '19A') or section.isdecimal() and 6 <= int(section) <= 23:
        return 'treasure_research'
    raise ValueError(f'Assign a localization group to {heading}')


MILITARY_CARD_GROUPS = {
    '原版地形选项及修正',
    '大典入口、分类统计与兵种修正',
    *(chinese for chinese, _ in MILITARY_CATEGORIES.values()),
}


def format_localization_files(language, loc):
    file_header = [f'l_{language}:', '',
                   ' # 此文件由构建生成。维护入口见源码目录 texts/README.md。',
                   ' # 每个键只定义一次。共用按钮在使用处标明。']
    files = {group: file_header.copy() for group in LOCALIZATION_GROUPS}
    previous_heading = {}
    seen = set()
    for heading, groups in LAYOUT:
        for comment, keys in groups:
            group = localization_group(heading, comment)
            lines = files[group]
            if previous_heading.get(group) != heading:
                lines.extend(['', ' # ' + '=' * 66, ' # ' + heading, ' # ' + '=' * 66])
                previous_heading[group] = heading
            lines.extend(['', ' # ' + comment])
            if keys == TERRAIN_LOCALIZATION:
                keys = ' '.join(sorted(key for key in loc if
                    key.startswith(('yongle_maa_choose_terrain_', 'yongle_maa_chosen_terrain_'))
                    or key.startswith('yongle_maa_') and key.endswith(('_study_1', '_study_2', '_study_3', '_terrain_total_text'))))
            for key in keys.split():
                assert key in loc, f'Missing localization: {key}'
                assert key not in seen, f'Duplicate localization: {key}'
                seen.add(key)
                value = loc[key].replace('\r\n', '\n').replace('\n', r'\n')
                lines.append(f' {key}:0 "{value}"')
    assert seen == loc.keys(), f'Place new localization in LAYOUT: {loc.keys() - seen}'
    return {f'localization/{language}/yongle_{group}_l_{language}.yml': '\n'.join(lines)
            for group, lines in files.items()}
