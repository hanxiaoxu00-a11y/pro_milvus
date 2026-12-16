# =============================================================================
# 01_scalar_query — 标量查询（Scalar Query）
# =============================================================================
"""
本文件教学演示使用 Milvus 标量字段进行条件筛选。

核心概念：
  - 标量字段 vs 向量字段
  - 过滤表达式（Filter Expression）
  - 标量查询的应用场景

标量字段类型：INT64、FLOAT、VARCHAR、BOOL
适用场景：按类别筛选、按时间范围、按数值范围、组合条件查询
"""

import random
import time
from dotenv import load_dotenv
from pymilvus import MilvusClient, FieldSchema, CollectionSchema, DataType
from rag_examples.milvus_config import MILVUS_URI, MILVUS_DB_NAME, DEFAULT_DIMENSION

load_dotenv()


# =============================================================================
# 示例 1: 准备测试数据
# =============================================================================

def prepare_test_collection():
    """准备标量查询测试用的 Collection 俗称建表"""
    random.seed(42)

    client = MilvusClient(uri=MILVUS_URI)
    client.use_database(MILVUS_DB_NAME)
    collection_name = "query1_BiaoLiang"

    if client.has_collection(collection_name):
        client.drop_collection(collection_name)

    fields = [
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=1000),
        FieldSchema(name="title", dtype=DataType.VARCHAR, max_length=256),
        FieldSchema(name="category", dtype=DataType.VARCHAR, max_length=64),
        FieldSchema(name="views", dtype=DataType.INT64),
        FieldSchema(name="price", dtype=DataType.FLOAT),
        FieldSchema(name="is_published", dtype=DataType.BOOL),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=DEFAULT_DIMENSION),
    ]
    schema = CollectionSchema(fields=fields)

    client.create_collection(
        collection_name=collection_name,
        schema=schema,
        metric_type="COSINE"
    )

    index_params = client.prepare_index_params()
    index_params.add_index(
        field_name="embedding",
        index_type="FLAT",
        metric_type="COSINE"
    )
    client.create_index(
        collection_name=collection_name,
        index_params=index_params
    )

    documents = [
        {
            "content": "君不见黄河之水天上来，奔流到海不复回。",
            "title": "将进酒节选",
            "category": "唐诗",
            "views": 1200,
            "price": 0.0,
            "is_published": True,
        },
        {
            "content": "床前明月光，疑是地上霜。举头望明月，低头思故乡。",
            "title": "静夜思",
            "category": "唐诗",
            "views": 1500,
            "price": 0.0,
            "is_published": True,
        },
        {
            "content": "花间一壶酒，独酌无相亲。举杯邀明月，对影成三人。",
            "title": "月下独酌",
            "category": "唐诗",
            "views": 1100,
            "price": 19.9,
            "is_published": True,
        },
        {
            "content": "大江东去，浪淘尽，千古风流人物。",
            "title": "念奴娇·赤壁怀古",
            "category": "宋词",
            "views": 1300,
            "price": 29.9,
            "is_published": True,
        },
        {
            "content": "明月几时有？把酒问青天。不知天上宫阙，今夕是何年。",
            "title": "水调歌头",
            "category": "宋词",
            "views": 1800,
            "price": 0.0,
            "is_published": True,
        },
        {
            "content": "寻寻觅觅，冷冷清清，凄凄惨惨戚戚。",
            "title": "声声慢",
            "category": "宋词",
            "views": 900,
            "price": 9.9,
            "is_published": False,
        },
        {
            "content": "话说天下大势，分久必合，合久必分。",
            "title": "三国演义开篇",
            "category": "三国演义",
            "views": 1600,
            "price": 39.9,
            "is_published": True,
        },
        {
            "content": "宴桃园豪杰三结义，斩黄巾英雄首立功。",
            "title": "桃园结义",
            "category": "三国演义",
            "views": 1400,
            "price": 0.0,
            "is_published": True,
        },
        {
            "content": "学而时习之，不亦说乎？有朋自远方来，不亦乐乎？",
            "title": "论语·学而",
            "category": "论语",
            "views": 700,
            "price": 0.0,
            "is_published": True,
        },
        {
            "content": "知之者不如好之者，好之者不如乐之者。",
            "title": "论语·雍也",
            "category": "论语",
            "views": 500,
            "price": 0.0,
            "is_published": True,
        },
    ]

    def mock_embedding():
        return [random.random() for _ in range(DEFAULT_DIMENSION)]

    data_to_insert = []
    for doc in documents:
        data_to_insert.append({
            "content": doc["content"],
            "title": doc["title"],
            "category": doc["category"],
            "views": doc["views"],
            "price": doc["price"],
            "is_published": doc["is_published"],
            "embedding": mock_embedding()
        })

    client.insert(collection_name, data_to_insert)
    # client.flush(collection_name)
    client.load_collection(collection_name)

    print(f"✓ 已创建测试集合：{collection_name}")
    print(f"  插入文档数：{len(documents)}")

    return client, collection_name


# =============================================================================
# 示例 2: 基础标量查询（单条件）
# =============================================================================

def basic_scalar_query(client, collection_name):
    """
    基础标量查询演示：  字段值精确条件 不走相似度
      1. 查询类别为'唐诗'的文档 → category == '唐诗'
      2. 查询浏览量>800 的文档 → views > 800
      3. 查询已发布的文档 → is_published == True
    """
    client.load_collection(collection_name)

    print(f"\n-- 示例 2.1: 查询类别为'唐诗'的文档（category == '唐诗'）")
    results = client.query(
        collection_name=collection_name,
        filter="category == '唐诗'",   
        output_fields=["title", "category", "views"],
        limit=3
    )
    for res in results:
        print(f"  - {res['title']} | 类别：{res['category']} | 浏览：{res['views']}")

    print(f"\n-- 示例 2.2: 查询浏览量>800 的文档（views > 800）")
    results = client.query(
        collection_name=collection_name,
        filter="views > 800",
        output_fields=["title", "views"],
        limit=10
    )
    for res in results:
        print(f"  - {res['title']} | 浏览：{res['views']}")

    print(f"\n-- 示例 2.3: 查询已发布的文档（is_published == True）")
    results = client.query(
        collection_name=collection_name,
        filter="is_published == True",
        output_fields=["title", "is_published", "category"],
        limit=10
    )
    for res in results:
        status = "✓" if res['is_published'] else "✗"
        print(f"  {status} {res['title']} {res['category']}")


# =============================================================================
# 示例 3: 组合条件查询
# =============================================================================

def compound_scalar_query(client, collection_name):
    """演示 and / or / in 等组合过滤条件"""
    print(f"\n-- 示例 3.1: 唐诗 类别且浏览量>600（category == '唐诗' and views > 600）")
    results = client.query(
        collection_name=collection_name,
        filter="category == '唐诗' and views > 600",
        output_fields=["title", "category", "views"],
        limit=10
    )
    for res in results:
        print(f"  - {res['title']} | 类别：{res['category']} | 浏览：{res['views']}")

    print(f"\n-- 示例 3.2: 唐诗 或 宋词 类别（category == '唐诗' or category == '宋词'）")
    results = client.query(
        collection_name=collection_name,
        filter="category == '唐诗' or category == '宋词'",
        output_fields=["title", "category"],
        limit=10
    )
    for res in results:
        print(f"  - {res['title']} | 类别：{res['category']}")

    print(f"\n-- 示例 3.3: 特定类别（category in ['唐诗', '论语']）")
    results = client.query(
        collection_name=collection_name,
        filter="category in ['唐诗', '论语']",
        output_fields=["title", "category"],
        limit=10
    )
    for res in results:
        print(f"  - {res['title']} | 类别：{res['category']}")

    print(f"\n-- 示例 3.4: 已发布且（浏览量>500 或价格=0）")
    results = client.query(
        collection_name=collection_name,
        filter="is_published == True and (views > 500 or price == 0)",
        output_fields=["title", "views", "price"],
        limit=10
    )
    for res in results:
        print(f"  - {res['title']} | 浏览：{res['views']} | 价格：{res['price']}")


# =============================================================================
# 示例 4: 范围查询
# =============================================================================

def range_query(client, collection_name):
    """演示数值范围查询（>=、<=、<、>）"""
    print(f"\n-- 示例 4.1: 浏览量在 500-1000 之间（views >= 500 and views <= 1000）")
    results = client.query(
        collection_name=collection_name,
        filter="views >= 500 and views <= 1000",
        output_fields=["title", "views"],
        limit=10
    )
    for res in results:
        print(f"  - {res['title']} | 浏览：{res['views']}")

    print(f"\n-- 示例 4.2: 价格<100 的文档（price < 100）")
    results = client.query(
        collection_name=collection_name,
        filter="price < 100",
        output_fields=["title", "price"],
        limit=10
    )
    for res in results:
        print(f"  - {res['title']} | 价格：¥{res['price']}")


# =============================================================================
# 示例 5: 标量 + 向量 查询
# =============================================================================

def scalar_plus_vector_search(client, collection_name):
    """演示向量检索与标量过滤结合使用"""
    random.seed(42)
    # 对要检索的问题进行向量化
    query_vector = [random.random() for _ in range(DEFAULT_DIMENSION)]

    print(f"\n-- 示例 5.1: 向量检索（无过滤），返回 Top-3")
    results = client.search(
        collection_name=collection_name,
        data=[query_vector],
        limit=3,
        output_fields=["title", "category", "views"]
    )
    print(f"  检索结果：")
    for hit in results[0]:
        print(f"  [相似度：{hit['distance']:.4f}] {hit['entity']['title']} | 类别：{hit['entity']['category']}")

    print(f"\n-- 示例 5.2: 向量检索 + 标量过滤（仅 product 类别）")
    results = client.search(
        collection_name=collection_name,
        data=[query_vector],
        limit=3,
        output_fields=["title", "category", "views"],
        filter="category == 'Product'"
    )
    print(f"  检索结果（仅 Product 类别）：")
    for hit in results[0]:
        print(f"  [相似度：{hit['distance']:.4f}] {hit['entity']['title']} | 类别：{hit['entity']['category']}")


# =============================================================================
# 示例 6: 标量查询最佳实践
# =============================================================================

def scalar_query_best_practices():
    """标量查询的最佳实践总结"""
    print(f"\n-- 示例 6: 标量查询最佳实践")
    print("""
  ┌─────────────────────────────────────────────────────────┐
  │ 标量查询最佳实践                                        │
  ├─────────────────────────────────────────────────────────┤
  │                                                         │
  │ 1. 过滤表达式语法                                        │
  │    - 等于：field == 'value'                             │
  │    - 不等于：field != 'value'                           │
  │    - 大于/小于：field > 100, field < 100                │
  │    - 大于等于/小于等于：field >= 100, field <= 100      │
  │    - 包含：field in ['a', 'b', 'c']                     │
  │    - 与/或：expr1 and expr2, expr1 or expr2             │
  │                                                         │
  │ 2. 性能优化建议                                          │
  │    - 标量字段建立索引（Milvus 会自动处理）              │
  │    - 避免在向量检索前做复杂标量过滤                     │
  │    - 先用向量检索召回，再用标量过滤精简                 │
  │                                                         │
  │ 3. 常见应用场景                                          │
  │    - 按类别/标签筛选内容                                │
  │    - 按时间范围过滤（最近 7 天、最近 30 天）             │
  │    - 按权限控制（只返回用户可访问的文档）               │
  │    - 按状态筛选（只返回已发布/审核通过的文档）          │
  │                                                         │
  │ 4. 注意事项                                              │
  │    - 字符串比较区分大小写                               │
  │    - 空值处理：field != '' 或 field IS NOT NULL         │
  │    - 特殊字符需要转义                                   │
  │                                                         │
  └─────────────────────────────────────────────────────────┘

  RAG 系统中的典型用法:

  场景：用户问"AI 相关的付费教程有哪些？"
  策略：向量检索 + 标量过滤

  ```python
  results = client.search(
      collection_name="knowledge_base",
      data=[query_vector],           # 问题的向量
      limit=5,
      filter="category == 'AI' and price > 0",  # 标量条件
      output_fields=["title", "content", "price"]
  )
  ```
""")


# =============================================================================
# 主程序入口
# =============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("  标量查询（Scalar Query）")
    print("=" * 70 + "\n")

    client, collection_name = prepare_test_collection()
    client = MilvusClient(uri=MILVUS_URI)
    client.use_database(MILVUS_DB_NAME)
    collection_name = "query1_BiaoLiang"
    basic_scalar_query(client, collection_name)
    compound_scalar_query(client, collection_name)
    range_query(client, collection_name)
    scalar_plus_vector_search(client, collection_name)
    scalar_query_best_practices()
