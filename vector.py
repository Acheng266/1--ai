"""
================================================================
向量化工具
文本分块和简单的向量搜索（后续可接入真实embedding模型）
================================================================
"""

import re
import math
from typing import List, Dict


def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    将长文本切分为多个chunk
    :param text: 原始文本
    :param chunk_size: 每块最大字符数
    :param overlap: 相邻块重叠字符数
    :return: chunk列表
    """
    if not text:
        return []

    # 按段落分割
    paragraphs = re.split(r'\n\s*\n', text)
    chunks = []
    current = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(current) + len(para) <= chunk_size:
            current += ("\n\n" + para if current else para)
        else:
            if current:
                chunks.append(current)
            # 如果段落本身超长，按句子再分
            if len(para) > chunk_size:
                sentences = re.split(r'[。！？.!?\n]', para)
                current = ""
                for sent in sentences:
                    sent = sent.strip()
                    if not sent:
                        continue
                    if len(current) + len(sent) <= chunk_size:
                        current += sent
                    else:
                        if current:
                            chunks.append(current)
                        current = sent
            else:
                current = para

    if current:
        chunks.append(current)

    return chunks


def simple_similarity(text_a: str, text_b: str) -> float:
    """
    简单的文本相似度计算（基于字符重叠）
    后续可替换为真实embedding向量余弦相似度
    :return: 0~1之间的相似度分数
    """
    if not text_a or not text_b:
        return 0.0

    a_chars = set(text_a.lower())
    b_chars = set(text_b.lower())

    intersection = a_chars & b_chars
    union = a_chars | b_chars

    if not union:
        return 0.0

    return len(intersection) / len(union)


def search_chunks(query: str, chunks: List[Dict], top_k: int = 5) -> List[Dict]:
    """
    在chunk列表中搜索最相关的内容
    :param query: 查询文本
    :param chunks: [{"text": "...", "doc_id": "...", ...}]
    :param top_k: 返回前K个结果
    :return: 排序后的结果列表
    """
    scored = []
    for chunk in chunks:
        score = simple_similarity(query, chunk.get("text", ""))
        scored.append({**chunk, "score": score})

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]


def count_tokens(text: str) -> int:
    """
    估算token数（简单版：中文1字=1.5token，英文1词=1token）
    """
    if not text:
        return 0

    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    english_words = len(re.findall(r'[a-zA-Z]+', text))
    numbers = len(re.findall(r'\d+', text))

    return int(chinese_chars * 1.5 + english_words + numbers * 0.5)