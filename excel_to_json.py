#!/usr/bin/env python3
import pandas as pd
import json
import os
from pykakasi import kakasi

def convert_excel_to_json(input_path, output_path=None):
    """
    处理Excel文件并输出JSON
    :param input_path: 输入Excel路径
    :param output_path: 输出JSON路径（默认同目录下生成同名.json）
    """
    # 读取Excel
    try:
        df = pd.read_excel(input_path, engine='openpyxl')
    except FileNotFoundError:
        raise FileNotFoundError(f"文件 {input_path} 不存在！")
    
    # 检查必要列
    required_columns = ['word', 'kana']
    if not all(col in df.columns for col in required_columns):
        missing = [col for col in required_columns if col not in df.columns]
        raise ValueError(f"Excel缺少必要列：{missing}")
    
    # 初始化pykakasi（汉字转平假名）
    kks = kakasi()
    kks.setMode('J', 'H')  # J: 汉字转假名, H: 平假名
    converter = kks.getConverter()
    
    # 处理数据
    
    def to_hiragana(text):
        try:
            return converter.do(text)
        except:
            return text  # 转换失败时返回原文本
    
    df['kana'] = df['kana'].apply(to_hiragana)
    df['word'] = df.apply(lambda row: row['kana'] if pd.isna(row['word']) else row['word'], axis=1)
    
    # 生成输出路径
    if not output_path:
        base_name = os.path.splitext(input_path)[0]
        output_path = f"{base_name}.json"
    
    # 保存为JSON
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(df.to_dict(orient='records'), f, ensure_ascii=False, indent=2)
    
    print(f"处理完成！JSON文件已保存至：{output_path}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("使用方法：python excel_to_json.py <输入Excel路径> [输出JSON路径]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        convert_excel_to_json(input_file, output_file)
    except Exception as e:
        print(f"错误：{str(e)}")
        sys.exit(1)



