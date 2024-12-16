import os

# 兜底大模型
GPT_MODEL = 'gpt-4o'
AZURE_OPENAI_API_KEY = "2f8aea96-35aa-47f4-8efe-01266b36c762"
# 嵌入模型名称
EMBEDDING_MODEL_NAME = "text-embedding-ada-002-2"
# 嵌入模型类型
EMBEDDING_MODEL_TYPE = "OpenAIEmbeddings"
# Vearch配置：连接知识库的默认配置
VEARCH_CONFIG = {
    "master_url": "http://qw-embedding-master.vectorbase.svc.lf10.n.jd.local",  # 主节点URL
    "router_url": "http://qw-embedding-router.vectorbase.svc.lf10.n.jd.local",  # 路由节点URL
    "db_name": "qw_knowledge_base",  # 数据库名称
    "space_name": "qw_embedding_kn",  # 空间名称
    "embedding_deminsion": 1536,  # 嵌入维度
}
# 日志数据存储路径
LOGGING_DIR = 'data/log/'

COLLECT_INFO = [{'col_name': '公司名称', 'value': '客户所在公司的名称', 'explanation': "例如北京健康有益科技有限公司、北京测试公司等工商注册公司名"},
                {'col_name': '联系人', 'value': '客户所提供的可进行联系的联系人的名字', 'explanation': "例如张三李四张女士李先生等联系人名"},
                {'col_name': '联系方式', 'value': '客户所提供的联系人的联系方式', 'explanation': "例如11位的电话号码"},
                {'col_name': '托寄物', 'value': '客户的发货品类', 'explanation': "例如生鲜、家电等运输货物品类"},
                {'col_name': '月发货单量', 'value': '每月的发货单量', 'explanation': "例如每月发XX单"},
                {'col_name': '月物流费用', 'value': '月物流费用', 'explanation': "例如每月XX元/块/万物流费用成本"},
                {'col_name': '产品价值', 'value': '单个产品的价格', 'explanation': "例如每件邮寄物品价值XX元"},
                {'col_name': '产品重量', 'value': '单个产品的重量或者每单重量', 'explanation': "例如每件邮寄物品重XX斤/公斤"},
                {'col_name': '发货地地址', 'value': '发货地地址', 'explanation': "例如XX省XX市XX县镇区XX号"},
                {'col_name': '目前使用快递', 'value': '当前使用的快递', 'explanation': "例如顺丰、中通、圆通、申通、韵达等"},
                {'col_name': '特殊物流服务类型', 'value': '客户选择的特殊物流服务类型', 'explanation': "例如大件、供应链、整车、冷链、以及国际物流中的一个"},
                ]

MAP_KEY_UNIT = {
    "发货地地址": "",
    "月发货单量": "单",
    "月物流费用": "元",
    "当前使用的快递": "",
    "物流服务类型": "",
    "产品重量": "公斤"
}

LLM_TRAIN_FORMAT = {
    "instruction": "",
    "input": "",
    "output": "",
    "history": []
}

AZURE_OPENAI_API_BASE = os.environ.get("AZURE_OPENAI_API_BASE", "http://gpt-proxy.jd.com/gateway/azure")
