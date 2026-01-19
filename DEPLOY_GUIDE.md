# 🚀 Hướng dẫn Deploy Streamlit App Miễn Phí

## 📋 Tổng quan các nền tảng miễn phí

### ⭐ **1. Streamlit Cloud (KHUYẾN NGHỊ NHẤT)**
**Website:** https://streamlit.io/cloud

**Ưu điểm:**
- ✅ **Miễn phí hoàn toàn** cho public repos
- ✅ **Deploy cực kỳ dễ** - chỉ cần connect GitHub repo
- ✅ **Tự động deploy** khi push code mới
- ✅ **HTTPS tự động**, domain đẹp: `your-app.streamlit.app`
- ✅ **Không bị sleep** - app chạy liên tục
- ✅ **Hỗ trợ file lớn** (models, data files)
- ✅ **Không cần cấu hình** - tự detect Streamlit app

**Nhược điểm:**
- ⚠️ Cần GitHub repo **public** (hoặc trả phí cho private)
- ⚠️ Giới hạn tài nguyên (nhưng đủ cho app test)

**Cách deploy:**
1. Push code lên GitHub (public repo)
2. Đăng ký tại https://share.streamlit.io
3. Click "New app" → chọn repo → chọn file `app_complete.py`
4. Deploy tự động!

---

### 🥈 **2. Render**
**Website:** https://render.com

**Ưu điểm:**
- ✅ **Free tier:** 750 giờ/tháng
- ✅ Deploy từ GitHub
- ✅ Hỗ trợ Docker
- ✅ Custom domain (trả phí)

**Nhược điểm:**
- ⚠️ App **sleep sau 15 phút** không dùng → cold start chậm
- ⚠️ Cần tạo `requirements.txt` và `Procfile`

**Cách deploy:**
1. Tạo `requirements.txt` (xem bên dưới)
2. Tạo `Procfile` với nội dung: `web: streamlit run app_complete.py --server.port=$PORT --server.address=0.0.0.0`
3. Push lên GitHub
4. Đăng ký Render → New Web Service → Connect GitHub
5. Chọn repo → Build command: `pip install -r requirements.txt` → Start command: `streamlit run app_complete.py --server.port=$PORT --server.address=0.0.0.0`

---

### 🥉 **3. Railway**
**Website:** https://railway.app

**Ưu điểm:**
- ✅ **Free tier:** $5 credit/tháng (đủ cho test)
- ✅ Deploy từ GitHub
- ✅ Auto-detect Streamlit
- ✅ Không bị sleep

**Nhược điểm:**
- ⚠️ Cần credit card (nhưng không charge nếu dùng free tier)
- ⚠️ Có thể hết credit nếu dùng nhiều

**Cách deploy:**
1. Đăng ký Railway (cần GitHub)
2. New Project → Deploy from GitHub repo
3. Railway tự detect Streamlit và deploy

---

### 4. **PythonAnywhere**
**Website:** https://www.pythonanywhere.com

**Ưu điểm:**
- ✅ Free tier có sẵn
- ✅ Dễ setup
- ✅ Có web editor

**Nhược điểm:**
- ⚠️ Cần setup thủ công hơn
- ⚠️ App sleep khi không dùng
- ⚠️ Domain: `yourusername.pythonanywhere.com`

**Cách deploy:**
1. Đăng ký tài khoản
2. Upload code lên server
3. Tạo web app → chọn Flask → chỉnh sửa WSGI file để chạy Streamlit
4. Cần cài đặt Streamlit qua Bash console

---

## 🎯 KHUYẾN NGHỊ: Streamlit Cloud

**Lý do:**
- Dễ nhất cho Streamlit apps
- Miễn phí hoàn toàn
- Không cần cấu hình phức tạp
- App chạy liên tục, không sleep

---

## 📝 Chuẩn bị files cần thiết

### 1. `requirements.txt`
Tạo file này trong thư mục gốc:

```txt
streamlit>=1.28.0
pandas>=1.5.0
numpy>=1.24.0
scikit-learn>=1.3.0
lightgbm>=4.0.0
xgboost>=2.0.0
matplotlib>=3.7.0
```

### 2. `.streamlit/config.toml` (tùy chọn)
Tạo thư mục `.streamlit` và file `config.toml`:

```toml
[server]
port = 8501
address = "0.0.0.0"
```

### 3. `.gitignore` (nếu chưa có)
```
__pycache__/
*.pyc
*.pkl
*.csv
.env
.DS_Store
```

---

## 🚀 Hướng dẫn deploy Streamlit Cloud (Chi tiết)

### Bước 1: Chuẩn bị GitHub repo

```bash
# Nếu chưa có git repo
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/yourusername/your-repo.git
git push -u origin main
```

**Lưu ý:** Repo phải **PUBLIC** để dùng free tier.

### Bước 2: Đăng ký Streamlit Cloud

1. Truy cập: https://share.streamlit.io
2. Đăng nhập bằng GitHub account
3. Authorize Streamlit Cloud

### Bước 3: Deploy App

1. Click **"New app"**
2. Chọn:
   - **Repository:** Chọn repo của bạn
   - **Branch:** `main` (hoặc branch bạn muốn)
   - **Main file path:** `app_complete.py`
3. Click **"Deploy"**

### Bước 4: Chờ deploy (2-5 phút)

Streamlit Cloud sẽ:
- Cài đặt dependencies từ `requirements.txt`
- Chạy app
- Tạo URL: `https://your-app-name.streamlit.app`

### Bước 5: Cập nhật code

Mỗi khi push code mới lên GitHub, Streamlit Cloud sẽ tự động redeploy!

---

## ⚠️ Lưu ý quan trọng

### 1. File paths trong code
App của bạn đang dùng relative paths:
```python
'process_data_module/encoders.pkl'
```

**Đảm bảo:**
- Tất cả files trong `process_data_module/` được commit vào GitHub
- Hoặc dùng absolute paths nếu cần

### 2. File size limits
- Streamlit Cloud: **1GB** cho toàn bộ repo
- Nếu models quá lớn, cân nhắc:
  - Dùng Git LFS
  - Hoặc host models ở nơi khác (Google Drive, S3) và download khi chạy

### 3. Environment variables
Nếu cần secrets, dùng Streamlit Cloud Secrets:
- Settings → Secrets → Thêm key-value pairs
- Truy cập trong code: `st.secrets["my_secret"]`

---

## 🔧 Troubleshooting

### Lỗi: "Module not found"
→ Kiểm tra `requirements.txt` có đủ dependencies không

### Lỗi: "File not found"
→ Đảm bảo các file `.pkl`, `.csv` đã được commit vào repo

### Lỗi: "App crashed"
→ Xem logs trong Streamlit Cloud dashboard để debug

### App chạy chậm
→ Có thể do:
- Models quá lớn → cần optimize
- Cold start lần đầu → bình thường
- Memory limit → cần upgrade plan

---

## 📊 So sánh nhanh

| Nền tảng | Dễ deploy | Free tier | Sleep? | Tốc độ |
|---------|-----------|-----------|--------|--------|
| **Streamlit Cloud** | ⭐⭐⭐⭐⭐ | ✅ Vô hạn | ❌ Không | ⚡⚡⚡ |
| **Render** | ⭐⭐⭐⭐ | ✅ 750h/tháng | ⚠️ Có | ⚡⚡ |
| **Railway** | ⭐⭐⭐⭐ | ✅ $5 credit | ❌ Không | ⚡⚡⚡ |
| **PythonAnywhere** | ⭐⭐⭐ | ✅ Có | ⚠️ Có | ⚡ |

---

## 🎉 Kết luận

**Cho app Streamlit của bạn, tôi khuyến nghị:**
1. **Streamlit Cloud** - Nếu repo có thể public
2. **Railway** - Nếu cần private repo
3. **Render** - Nếu muốn alternative miễn phí

**Bắt đầu ngay:** https://share.streamlit.io 🚀
