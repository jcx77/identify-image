"""
搜索测试脚本 - 帮助诊断识别率问题
"""
import image_search

# 启用调试模式
image_search.DEBUG_MODE = True

# 加载索引
print("加载索引...")
index_data = image_search.load_index()

# 测试查询
test_queries = [
    "猫",
    "风景",
    "人物",
    "建筑",
    "食物",
]

print("\n" + "="*60)
print("开始测试搜索")
print("="*60)

for query in test_queries:
    print(f"\n{'─'*60}")
    print(f"测试查询: {query}")
    print(f"{'─'*60}")

    results = image_search.search_by_text(query, index_data, top_k=5)

    if results:
        print(f"\n找到 {len(results)} 个结果:")
        for i, r in enumerate(results, 1):
            print(f"  [{i}] 分数: {r['score']:.4f} - {r['filename']}")
    else:
        print("  未找到结果")

print("\n" + "="*60)
print("测试完成")
print("="*60)
