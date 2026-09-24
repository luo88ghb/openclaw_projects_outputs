from io import BytesIO
from PIL import Image
from google import genai
from google.genai import types

# 初始化 Client (預設會自動讀取 GEMINI_API_KEY 環境變數)
client = genai.Client(api_key="AIzaSyCqHwOE8zim42ZttoJs55q_IDx-D2K38jQ")

# 定義使用者的圖片生成需求
user_prompt = "一隻可愛的柴犬穿著太空衣，在火星上喝珍珠奶茶，高畫質3D渲染"

print("正在生成圖片，請稍候...")

# 呼叫 Imagen 3 模型
# 呼叫 Imagen 3 模型
result = client.models.generate_images(
    model='imagen-3.0-generate-001',  # 這裡將 002 改成 001
    prompt=user_prompt,
    config=types.GenerateImagesConfig(
        number_of_images=1,
        aspect_ratio="1:1",
        output_mime_type="image/jpeg",
    )
)

# 將回傳的位元組資料轉換為圖片並儲存
for i, generated_image in enumerate(result.generated_images):
    image = Image.open(BytesIO(generated_image.image.image_bytes))
    image.save(f"generated_image_{i}.jpg")
    print(f"圖片已成功儲存為 generated_image_{i}.jpg！ 🎉")