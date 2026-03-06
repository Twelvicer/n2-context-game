import json
import numpy as np
import gensim
from gensim.models import KeyedVectors
from scipy.spatial.distance import cosine
import random

# 加载词库
with open("n2_vocab.json", "r", encoding="utf-8") as f:
    vocab_list = json.load(f)

# 加载 chiVe 模型
model = KeyedVectors.load("chive-1.3-mc90.kv", mmap='r')

# ----------- 修正点 1：类外部的工具函数 -----------
def calculate_similarity(vec1, vec2):
    """计算余弦相似度（范围 0~1，越大越相似）"""
    if vec1 is None or vec2 is None:
        return 0.0
    return 1 - cosine(vec1, vec2)

# ----------- 修正点 2：补全 ContextoGame 类 -----------
class ContextoGame:
    def __init__(self, vocab_list, model):
        self.vocab_list = vocab_list
        self.model = model
        self.target = None
        self.target_vec = None
        for _ in range(1000):
            candidate = random.choice(self.vocab_list)
            vec = self.get_word_vector(candidate["kana"])
            if vec is not None:
                self.target = candidate
                self.target_vec = vec
                break
        if self.target is None:
            self.target = random.choice(self.vocab_list)
    
    # ----------- 修正点 3：补全 get_word_vector 方法 -----------
    def get_word_vector(self, word):
        """获取单词的词向量（优先假名，其次汉字）"""
        # 查找词库中对应的假名
        target_item = next(
            (item for item in self.vocab_list 
             if item["word"] == word or item["kana"] == word),
            None
        )
        if not target_item:
            return None
        # 优先使用假名查询词向量
        kana = target_item["kana"]
        try:
            return self.model.get_vector(kana)
        except KeyError:
            # 假名未找到时尝试汉字
            try:
                return self.model.get_vector(target_item["word"])
            except KeyError:
                return None
    
    def calculate_similarity(self, guess_word):
        guess_vec = self.get_word_vector(guess_word)
        return calculate_similarity(self.target_vec, guess_vec)  # 调用外部工具函数
    
    def gameplay(self, max_attempts=20):
        print(f"目标词词性：{self.target['pos']}\n")
        for attempt in range(1, max_attempts + 1):
            guess = input(f"第{attempt}次猜测：").strip()
            
            # 检查是否为合法词汇
            if not any(item["word"] == guess or item["kana"] == guess 
                       for item in self.vocab_list):
                print("⚠️ 该词不在N2词库中！")
                continue
            
            # 计算相似度
            similarity = self.calculate_similarity(guess)
            
            # 检查是否猜中
            guessed_item = next(
                item for item in self.vocab_list 
                if item["word"] == guess or item["kana"] == guess
            )
            if guessed_item["kana"] == self.target["kana"]:
                print(f"🎉 正确！目标词是 {self.target['word']}（{self.target['kana']}）")
                return
            
            # 反馈提示
            print(f"相似度：{similarity:.2%} → 继续努力！")
        
        print(f"游戏结束！正确答案是 {self.target['word']}（{self.target['kana']}）")

if __name__ == "__main__":
    game = ContextoGame(vocab_list, model)
    game.gameplay()
