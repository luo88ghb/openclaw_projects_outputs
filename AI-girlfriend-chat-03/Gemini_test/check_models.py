from google import genai
import time

def filter_and_test_models():
    api_key = input("請貼上您的 Google Gemini API Key: ").strip()
    if not api_key:
        print("未輸入 API Key。")
        return

    try:
        client = genai.Client(api_key=api_key)
        print("\n取得模型總清單中... ⏳")
        all_models = client.models.list()
        
        # 1. 預先強力篩選：保留 gemini 與 imagen，剔除 gemma 與其他不相關模型
        target_models = []
        for model in all_models:
            name = model.name.lower()
            if ('gemini' in name or 'imagen' in name) and 'gemma' not in name and 'embedding' not in name:
                target_models.append(model)
        
        print(f"\n過濾完成！共找出 {len(target_models)} 個主要聊天與生圖模型。\n")
        print("=== 開始進行精準測試 (為避開頻率限制，每個模型間隔 4 秒) ===")
        
        valid_count = 0
        for model in target_models:
            print(f"\n正在測試: {model.name}")
            
            # 生圖模型不需要也無法進行文字對話測試
            if 'imagen' in model.name:
                print("👉 [跳過測試] 這是生圖模型。如先前確認，需綁定計費帳戶才能使用。")
                continue
                
            try:
                # 只對 Gemini 對話模型發送極簡測試
                client.models.generate_content(
                    model=model.name,
                    contents="hi"
                )
                print("✅ [測試成功] 此模型可正常對話！")
                valid_count += 1
                
            except Exception as e:
                # 印出最原始的錯誤訊息
                print(f"❌ [測試失敗] 錯誤原因: {e}")
            
            # 強制等待 4 秒，確保不會超過免費版 15 RPM 的限制
            time.sleep(4)

        print("\n=========================================")
        print(f"🏁 測試完畢！您的金鑰真正可以使用的對話模型有 {valid_count} 個。")
        print("=========================================")

    except Exception as e:
        print(f"\n❌ 系統發生嚴重錯誤：{e}")

if __name__ == "__main__":
    filter_and_test_models()