"""
Mock 数据生成器 — AI CRM 原型
使用 Faker 生成中文模拟数据，固定随机种子保证可复现
"""

import random
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker

# ── 固定种子 + 中文 Faker ─────────────────────────────
SEED = 42
random.seed(SEED)
fake = Faker("zh_CN")
Faker.seed(SEED)

# ── 常量 ──────────────────────────────────────────────

INDUSTRIES = ["互联网/IT", "金融", "制造业", "零售/电商", "医疗健康", "教育", "房地产", "物流", "能源", "消费品"]
CUSTOMER_STATUSES = ["潜在客户", "意向客户", "合作中", "已签约", "流失"]
DEAL_STAGES = ["线索", "初步接触", "需求分析", "方案报价", "商务谈判", "已成交", "已关闭"]
TICKET_STATUSES = ["待处理", "处理中", "已解决", "已关闭"]
TICKET_PRIORITIES = ["紧急", "高", "普通", "低"]
ACTIVITY_TYPES = ["邮件", "电话", "会议", "微信", "备注"]
REGIONS = ["华东", "华南", "华北", "华中", "西南", "西北", "东北"]

SALES_REPS = ["张伟", "李娜", "王强", "赵敏", "陈磊", "刘芳", "孙涛", "周洋"]
SUPPORT_AGENTS = ["林小红", "黄大明", "吴晓燕", "郑国栋", "钱丽丽"]
SUPPORT_GROUPS = ["技术支持组", "客服一组", "客服二组", "VIP 客户组"]

# ── 真实感中文备注池（替代 Faker 中文 sentence() 乱码问题）──

CUSTOMER_NOTES = [
    "通过行业展会获取的线索，对我方 AI 模块表现出浓厚兴趣。",
    "CEO 是老客户介绍，信任基础较好，后续推进顺利。",
    "目前使用竞品系统，合同还有 6 个月到期，到期前 3 个月重点跟进。",
    "预算已批，正在对比 3 家供应商，需尽快安排产品演示。",
    "该客户为集团下属子公司，采购需走集团统一招标流程。",
    "去年 Q4 曾试用过免费版，后因预算冻结暂停，今年重新启动评估。",
    "关键决策人 CTO 下月离职，需关注交接进展和新决策人关系建立。",
    "已签约客户，正在推进二期增购，预计追加 30 万/年。",
    "客户满意度较高，上月 NPS 评分 9 分，可作为标杆案例对外宣传。",
    "近期组织架构调整，采购权从 IT 部转移到采购部，关系需重新建立。",
    "受行业政策影响，客户今年预算缩减 20%，需调低预期。",
    "客户近期完成 B 轮融资，预算充足，可推荐高级版本。",
    "参加过我方线上直播活动，主动留下了联系方式，属于 inbound 线索。",
    "老客户续约谈判中，客户要求增加 2 个定制功能模块。",
    "该客户为头部企业，签约后可带动同行业其他客户，战略价值高。",
    "目前合作中的模块使用情况良好，技术团队反馈系统稳定性不错。",
    "客户要求本地化部署方案，需协调技术团队评估可行性。",
    "上季度有过一次投诉（响应慢），已妥善处理，目前关系稳定。",
    "潜在客户，之前邮件沟通 3 次未回复，建议尝试电话触达。",
    "客户 CFO 对 ROI 测算要求严格，需准备详细的成本效益分析报告。",
]

CONTACT_NOTES = [
    "技术背景出身，沟通效率高，是产品选型的关键评估人。",
    "性格直爽，决策果断，不喜欢冗长的销售流程。",
    "首次接触时对我方产品功能表示认可，但担心实施周期。",
    "曾在竞品公司任职，对我们的优势和劣势都比较了解。",
    "微信回复较慢，建议优先使用邮件或电话沟通。",
    "关注数据安全和合规，需准备相关资质证明材料。",
    "是内部推进的 champion，积极帮我们推动内部评审流程。",
    "偏好周三/周四下午沟通，尽量避免周一上午打扰。",
    "负责日常运维对接，对系统稳定性要求较高。",
    "有决策权，但习惯听取下属技术评估意见后再做判断。",
    "之前参加过我们的线下沙龙，对 AI 赋能话题非常感兴趣。",
    "联系频率建议每月 1-2 次，过于频繁可能引起反感。",
    "关键人脉，与客户 CEO 关系密切，可通过其影响最终决策。",
    "负责合同条款谈判，对付款方式和质保条款比较敏感。",
    "新接手该客户，还在建立信任阶段，需多提供行业洞察和案例。",
]

DEAL_NOTES = [
    "客户要求 3 个月内完成上线，时间紧迫，需协调实施资源。",
    "竞品报价比我方低约 15%，需强调差异化优势而非打价格战。",
    "方案已通过技术评审，下一步等待 CFO 审批预算。",
    "客户内部 champion 推动力强，预计本月内可签单。",
    "金额较大，需走特批流程，已提交 VP 审批。",
    "客户要求先做 POC 验证，周期约 2 周，结果将直接影响采购决策。",
    "合同条款已基本确认，法务在做最后一轮审查。",
    "预计成交日因客户内部流程延迟，已推后 2 周。",
    "客户有意向同时采购 CRM 和营销自动化两个模块，可打包报价。",
    "多部门联合采购，需分别对接 IT、财务和业务部门的需求。",
    "前期投入了较多售前资源，包括 3 次 Demo 和 1 次 POC，转化概率高。",
    "折扣已给到最大限度，无进一步降价空间，需通过增值服务打动客户。",
    "商机由合作伙伴推荐，需支付 10% 渠道佣金。",
    "客户 CFO 要求对比 3 年 TCO（总拥有成本），已提交分析报告。",
    "竞争进入最后阶段，只剩我方和另一家竞品，预计下周出结果。",
]

# ── 数据生成函数 ──────────────────────────────────────

def generate_customers(n: int = 50) -> pd.DataFrame:
    """生成客户公司数据"""
    customers = []
    base_date = datetime(2025, 1, 1)

    for i in range(1, n + 1):
        created = base_date + timedelta(days=random.randint(0, 520))

        customers.append({
            "客户ID": f"CUST-{i:04d}",
            "公司名称": fake.company(),
            "行业": random.choice(INDUSTRIES),
            "员工规模": random.choice(["1-50人", "51-200人", "201-500人", "501-1000人", "1000人以上"]),
            "区域": random.choice(REGIONS),
            "状态": random.choice(CUSTOMER_STATUSES),
            "官网": fake.url(),
            "联系电话": fake.phone_number(),
            "地址": fake.address(),
            "创建日期": created.strftime("%Y-%m-%d"),
            "最后跟进": (created + timedelta(days=random.randint(1, 400))).strftime("%Y-%m-%d"),
            "备注": random.choice(CUSTOMER_NOTES),
        })

    df = pd.DataFrame(customers)
    return df


def generate_contacts(n: int = 80) -> pd.DataFrame:
    """生成联系人数据，关联到客户"""
    # 先有客户数据
    customer_ids = [f"CUST-{i:04d}" for i in range(1, 51)]

    contacts = []
    titles = ["CEO", "CTO", "CFO", "技术总监", "产品经理", "市场总监", "销售经理",
              "采购经理", "运营总监", "项目经理", "HR 总监", "VP", "部门主管"]

    for i in range(1, n + 1):
        contacts.append({
            "联系人ID": f"CONT-{i:04d}",
            "姓名": fake.name(),
            "职位": random.choice(titles),
            "电话": fake.phone_number(),
            "邮箱": fake.email(),
            "微信": f"wx_{fake.user_name()}",
            "所属客户ID": random.choice(customer_ids),
            "是否决策人": random.choice([True, False]),
            "备注": random.choice(CONTACT_NOTES),
        })

    df = pd.DataFrame(contacts)
    return df


def generate_deals(n: int = 30) -> pd.DataFrame:
    """生成商机/交易数据，关联到客户"""
    customer_ids = [f"CUST-{i:04d}" for i in range(1, 51)]
    base_date = datetime(2025, 1, 1)

    deals = []
    for i in range(1, n + 1):
        stage = random.choice(DEAL_STAGES)
        amount = random.randint(10000, 2000000)
        created = base_date + timedelta(days=random.randint(0, 520))
        expected_close = created + timedelta(days=random.randint(14, 180))

        deals.append({
            "商机ID": f"DEAL-{i:04d}",
            "商机名称": f"{fake.company()} - {random.choice(['SaaS 订阅', '软件采购', '咨询服务', '定制开发', '运维支持', '培训服务'])}",
            "关联客户ID": random.choice(customer_ids),
            "金额": amount,
            "阶段": stage,
            "预计成交日": expected_close.strftime("%Y-%m-%d"),
            "创建日期": created.strftime("%Y-%m-%d"),
            "负责人": random.choice(SALES_REPS),
            "成交概率": random.randint(5, 95),
            "备注": random.choice(DEAL_NOTES),
        })

    df = pd.DataFrame(deals)
    return df


def generate_tickets(n: int = 20) -> pd.DataFrame:
    """生成工单数据，关联到客户"""
    customer_ids = [f"CUST-{i:04d}" for i in range(1, 51)]
    base_date = datetime(2025, 1, 1)

    ticket_contents = [
        "系统登录失败，提示账号异常，已尝试多次仍无法登录。",
        "购买的 SaaS 服务功能与合同描述不符，缺少数据分析模块。",
        "希望了解专业版和企业版的区别，以及升级费用。",
        "退款申请：购买后 3 天内发现不适用，要求全额退款。",
        "API 接口调用频繁超时，影响正常业务流程。",
        "数据看板无法正常显示，报错 500。",
        "需要增加 10 个用户账号，请协助处理。",
        "客户投诉：售后响应太慢，等待超过 48 小时。",
        "批量导入功能异常，CSV 文件无法解析。",
        "移动端适配问题，iOS 端页面排版错乱。",
    ]

    tickets = []
    for i in range(1, n + 1):
        created = base_date + timedelta(days=random.randint(0, 520))

        tickets.append({
            "工单ID": f"TKT-{i:04d}",
            "标题": random.choice([
                "系统登录异常",
                "功能与合同不符",
                "版本升级咨询",
                "退款申请",
                "API 超时问题",
                "看板报错 500",
                "账号扩容申请",
                "售后响应投诉",
                "导入功能异常",
                "移动端适配问题",
            ]),
            "内容": random.choice(ticket_contents),
            "关联客户ID": random.choice(customer_ids),
            "状态": random.choice(TICKET_STATUSES),
            "优先级": random.choice(TICKET_PRIORITIES),
            "创建日期": created.strftime("%Y-%m-%d"),
            "处理人": random.choice(SUPPORT_AGENTS),
            "处理组": random.choice(SUPPORT_GROUPS),
        })

    df = pd.DataFrame(tickets)
    return df


def generate_activities(n: int = 50) -> pd.DataFrame:
    """生成沟通活动记录，关联到客户或商机"""
    customer_ids = [f"CUST-{i:04d}" for i in range(1, 51)]
    deal_ids = [f"DEAL-{i:04d}" for i in range(1, 31)]
    base_date = datetime(2025, 1, 1)

    activities = []
    for i in range(1, n + 1):
        activity_type = random.choice(ACTIVITY_TYPES)
        created = base_date + timedelta(days=random.randint(0, 520))

        summary_map = {
            "邮件": random.choice([
                "发送产品介绍资料", "回复客户技术问题", "发送报价单", "跟进合同签署进度",
                "发送会议邀请", "感谢信", "发送使用教程",
            ]),
            "电话": random.choice([
                "初步需求沟通", "产品演示邀约", "报价方案讨论", "合同条款确认",
                "售后回访", "投诉处理跟进",
            ]),
            "会议": random.choice([
                "产品 Demo 演示", "需求调研会议", "合同谈判", "项目启动会",
                "季度业务回顾 QBR", "技术方案评审",
            ]),
            "微信": random.choice([
                "客户咨询回复", "发送产品更新通知", "节日问候", "确认拜访时间",
                "分享行业报告",
            ]),
            "备注": random.choice([
                "客户内部审批中", "竞品也在接触", "客户关键人已离职", "预算已获批",
                "需尽快安排 Demo",
            ]),
        }

        activities.append({
            "活动ID": f"ACT-{i:04d}",
            "类型": activity_type,
            "摘要": summary_map[activity_type],
            "关联客户ID": random.choice(customer_ids),
            "关联商机ID": random.choice(deal_ids) if random.random() > 0.3 else None,
            "执行人": random.choice(SALES_REPS + SUPPORT_AGENTS),
            "日期": created.strftime("%Y-%m-%d %H:%M"),
            "详情": fake.paragraph(),
        })

    df = pd.DataFrame(activities)
    df = df.sort_values("日期", ascending=False).reset_index(drop=True)
    return df


# ── 辅助查询函数 ──────────────────────────────────────

def get_customer_name(customer_id: str, customers_df: pd.DataFrame) -> str:
    """根据客户ID获取公司名称"""
    match = customers_df[customers_df["客户ID"] == customer_id]
    if not match.empty:
        return match.iloc[0]["公司名称"]
    return "未知客户"
