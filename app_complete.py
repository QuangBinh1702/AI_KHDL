"""
🎯 COMPLETE BOOK GENRE PREDICTION APP
App nhận RAW INPUT và tự động xử lý qua pipeline đầy đủ
"""

import streamlit as st
import pandas as pd
import numpy as np
import pickle
import re
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# ==================== CONFIGURATION ====================
st.set_page_config(
    page_title="Book Genre Prediction - Complete Pipeline",
    page_icon="📚",
    layout="wide"
)

# ==================== PIPELINE CLASS ====================
class BookFeatureProcessor:
    """
    Pipeline xử lý đầy đủ từ raw input → processed features
    Theo đúng quy trình trong notebook feature_engineering_final (1).ipynb
    """
    
    def __init__(self):
        self.scaler = None
        self.encoders = None
        self.train_medians = {}
        self.numeric_features = []
        self.cat_cols = []
        
    def load_artifacts(self):
        """Load các artifacts đã train"""
        try:
            # Load encoders (author, publisher, supplier, cover, genre)
            with open('process_data_module/encoders.pkl', 'rb') as f:
                self.encoders = pickle.load(f)
            
            # Load scaler (StandardScaler)
            with open('process_data_module/scaler.pkl', 'rb') as f:
                self.scaler = pickle.load(f)
            
            # Load train medians (cho fill missing size)
            with open('process_data_module/train_medians.pkl', 'rb') as f:
                self.train_medians = pickle.load(f)
            
            # Load numeric features list
            with open('process_data_module/numeric_features.pkl', 'rb') as f:
                self.numeric_features = pickle.load(f)
            
            # Load categorical columns list
            with open('process_data_module/cat_cols.pkl', 'rb') as f:
                self.cat_cols = pickle.load(f)
            
            return True
        except Exception as e:
            st.error(f"❌ Lỗi load artifacts: {str(e)}")
            st.error(f"Chi tiết: {str(e)}")
            return False
    
    def extract_size_features(self, df):
        """Trích xuất width, height, thickness từ size"""
        def process_size(size):
            if pd.isna(size):
                return None, None, None
            
            s = str(size).lower().replace('cm', '').replace(',', '.')
            numbers = re.findall(r"[-+]?\d*\.\d+|\d+", s)
            
            try:
                numbers = [float(n) for n in numbers]
            except:
                return None, None, None
            
            if len(numbers) > 3:
                numbers = numbers[-3:]
            
            dims = sorted(numbers)
            if len(dims) == 3:
                return dims[2], dims[1], dims[0]  # height, width, thickness
            elif len(dims) == 2:
                return dims[1], dims[0], None
            elif len(dims) == 1:
                return dims[0], None, None
            else:
                return None, None, None
        
        df[['size_height', 'size_width', 'size_thickness']] = df['size'].apply(
            lambda x: pd.Series(process_size(x))
        )
        
        return df
    
    def fill_size_missing(self, df):
        """Fill missing size values với median từ train"""
        size_cols = ['size_height', 'size_width', 'size_thickness']
        
        # Sử dụng train_medians đã lưu từ training
        for col in size_cols:
            if col in df.columns:
                global_median_key = f'{col}_global'
                if global_median_key in self.train_medians:
                    # Dùng global median từ train
                    global_median = self.train_medians[global_median_key]
                    df[col] = df[col].fillna(global_median)
                else:
                    # Fallback nếu không có trong train_medians
                    default_medians = {
                        'size_height': 20.0,
                        'size_width': 14.0,
                        'size_thickness': 1.5
                    }
                    df[col] = df[col].fillna(default_medians.get(col, 0))
        
        return df
    
    def create_physical_features(self, df):
        """Tạo features từ kích thước vật lý"""
        df['surface_area'] = df['size_height'] * df['size_width']
        df['volume'] = df['size_height'] * df['size_width'] * df['size_thickness']
        df['aspect_ratio'] = df['size_height'] / df['size_width']
        df['aspect_ratio'] = df['aspect_ratio'].replace([np.inf, -np.inf], np.nan).fillna(1.0)
        return df
    
    def create_price_features(self, df):
        """Tạo features từ giá"""
        df['price_per_page'] = df['original_price'] / (df['pages'] + 1)
        df['log_price_per_page'] = np.log1p(df['price_per_page'])
        df['weight_per_page'] = df['weight'] / (df['pages'] + 1)
        df['price_to_weight'] = df['original_price'] / (df['weight'] + 1)
        return df
    
    def create_temporal_features(self, df):
        """Tạo features từ thời gian"""
        CURRENT_YEAR = 2026
        df['book_age'] = CURRENT_YEAR - df['publish_year']
        return df
    
    def group_rare_values(self, df, col, threshold=30):
        """Gom nhóm giá trị hiếm thành 'Other' - SỬ DỤNG ENCODER ĐÃ HỌC"""
        # Lấy các giá trị đã được train biết từ encoder
        if col in self.encoders:
            encoder = self.encoders[col]
            known_values = set(encoder.classes_)
            
            # Map unseen values → 'Other'
            def map_to_known(val):
                return val if val in known_values else 'Other'
            
            df[col] = df[col].apply(map_to_known)
        
        return df
    
    def frequency_encode(self, df, col):
        """KHÔNG CẦN - notebook dùng LabelEncoder, không phải frequency encoding"""
        pass
    
    def simplify_cover(self, df):
        """Chuẩn hóa cover type - PHẢI GIỐNG NOTEBOOK"""
        def map_cover(val):
            val = str(val).lower().strip()
            if 'cứng' in val or 'hard' in val:
                return 'bìa cứng'
            elif 'mềm' in val or 'soft' in val or 'paper' in val:
                return 'bìa mềm'
            else:
                return 'other'
        
        df['cover'] = df['cover'].apply(map_cover)
        return df
    
    def encode_categorical(self, df, col):
        """Label encode categorical column sử dụng encoder đã train"""
        if col not in self.encoders:
            st.warning(f"⚠️ Không tìm thấy encoder cho {col}")
            return df
        
        encoder = self.encoders[col]
        
        # Safe transform: unseen values → 'Other' 
        def safe_transform(values, enc):
            result = []
            for val in values:
                if val in enc.classes_:
                    result.append(enc.transform([val])[0])
                else:
                    # Gán về 'Other' nếu có, không thì về 0
                    if 'Other' in enc.classes_:
                        result.append(enc.transform(['Other'])[0])
                    else:
                        result.append(0)
            return result
        
        df[col] = safe_transform(df[col], encoder)
        return df
    
    def drop_unnecessary_cols(self, df):
        """Drop các cột không cần thiết"""
        drop_cols = ['title', 'url', 'size', 'sale_price', 'discount_percent', 'language']
        df = df.drop(columns=drop_cols, errors='ignore')
        return df
    
    def scale_features(self, df):
        """Scale numeric features - CHỈ SCALE NUMERIC, KHÔNG SCALE CATEGORICAL"""
        # Chỉ scale những columns trong numeric_features list
        cols_to_scale = [col for col in self.numeric_features if col in df.columns]
        
        if len(cols_to_scale) > 0:
            df[cols_to_scale] = self.scaler.transform(df[cols_to_scale])
        
        return df
    
    def process(self, df):
        """
        Pipeline đầy đủ: Raw input → Processed features
        Theo đúng notebook feature_engineering_final (1).ipynb
        """
        # Bước 1: Extract size features
        df = self.extract_size_features(df)
        
        # Bước 2: Fill missing size values
        df = self.fill_size_missing(df)
        
        # Bước 3: Create additional features
        df = self.create_physical_features(df)
        df = self.create_price_features(df)
        df = self.create_temporal_features(df)
        
        # Bước 4: Encode categorical features (LabelEncoder)
        # Author
        df = self.group_rare_values(df, 'author', 30)
        df = self.encode_categorical(df, 'author')
        
        # Publisher
        df = self.group_rare_values(df, 'publisher', 30)
        df = self.encode_categorical(df, 'publisher')
        
        # Supplier
        df = self.group_rare_values(df, 'supplier', 50)
        df = self.encode_categorical(df, 'supplier')
        
        # Cover (simplify trước, encode sau)
        df = self.simplify_cover(df)
        df = self.encode_categorical(df, 'cover')
        
        # Bước 5: Drop unnecessary columns
        df = self.drop_unnecessary_cols(df)
        
        # Bước 6: Fill any remaining missing values
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            df[col] = df[col].fillna(0)
        
        # Bước 7: Scale features (CHỈ NUMERIC, không scale categorical)
        df = self.scale_features(df)
        
        # Bước 8: Đảm bảo columns theo đúng thứ tự như lúc train
        # Đọc thứ tự columns từ processed file
        expected_cols = ['original_price', 'author', 'publisher', 'supplier', 'pages', 
                        'cover', 'publish_year', 'weight', 'size_height', 'size_width', 
                        'size_thickness', 'surface_area', 'volume', 'aspect_ratio', 
                        'price_per_page', 'log_price_per_page', 'weight_per_page', 
                        'price_to_weight', 'book_age']
        
        # Reorder columns theo đúng thứ tự
        df = df[expected_cols]
        
        return df

# ==================== LOAD MODELS & PROCESSOR ====================
@st.cache_resource
def load_models_and_processor():
    """Load tất cả models và khởi tạo processor"""
    try:
        # Khởi tạo processor
        processor = BookFeatureProcessor()
        if not processor.load_artifacts():
            return None, None, None
        
        # Load genre names
        genre_names = processor.encoders['genre'].classes_
        
        # Dictionary lưu các models
        models = {}
        
        # 1. Load LightGBM model
        try:
            with open('process_data_module/lgbm_best_model.pkl', 'rb') as f:
                models['LightGBM'] = pickle.load(f)
            st.sidebar.success("✅ LightGBM loaded")
        except Exception as e:
            st.sidebar.error(f"❌ LightGBM: {str(e)}")
        
        # 2. Load XGBoost model
        try:
            with open('process_data_module/xgbm_best_model.pkl', 'rb') as f:
                models['XGBoost'] = pickle.load(f)
            st.sidebar.success("✅ XGBoost loaded")
        except Exception as e:
            st.sidebar.warning(f"⚠️ XGBoost: {str(e)}")
        
        # 3. Load Random Forest model
        try:
            with open('process_data_module/random_forest_model_final.pkl', 'rb') as f:
                models['Random Forest'] = pickle.load(f)
            st.sidebar.success("✅ Random Forest loaded")
        except Exception as e:
            st.sidebar.warning(f"⚠️ Random Forest: {str(e)}")
        
        # 4. Load Logistic Regression model
        try:
            with open('process_data_module/lr_best_model.pkl', 'rb') as f:
                models['Logistic Regression'] = pickle.load(f)
            st.sidebar.success("✅ Logistic Regression loaded")
        except Exception as e:
            st.sidebar.warning(f"⚠️ Logistic Regression: {str(e)}")
        
        # Check if at least one model loaded
        if len(models) == 0:
            st.error("❌ Không tìm thấy model nào!")
            return None, None, None
        
        return models, processor, genre_names
    
    except Exception as e:
        st.error(f"❌ Lỗi load models: {str(e)}")
        return None, None, None

# ==================== MAIN APP ====================
def main():
    st.title("📚 Book Genre Prediction - Complete Pipeline")
    st.markdown("### Nhập dữ liệu **RAW** (chưa xử lý) - App sẽ tự động xử lý!")
    st.markdown("---")
    
    # Load models & processor
    models, processor, genre_names = load_models_and_processor()
    
    if models is None or processor is None:
        st.error("Không thể load models hoặc processor!")
        st.info("""
        **Yêu cầu:**
        1. File `process_data_module/lgbm_best_model.pkl` (LightGBM)
        2. File `process_data_module/xgbm_best_model.pkl` (XGBoost)
        3. File `process_data_module/random_forest_model_final.pkl` (Random Forest)
        4. File `process_data_module/lr_best_model.pkl` (Logistic Regression)
        5. File `process_data_module/encoders.pkl` (LabelEncoders)
        6. File `process_data_module/scaler.pkl` (StandardScaler)
        7. File `process_data_module/train_medians.pkl` (medians)
        8. File `process_data_module/numeric_features.pkl` (list columns)
        9. File `process_data_module/cat_cols.pkl` (list categorical)
        
        **Chạy notebook `all_models_training.ipynb` để tạo 4 models!**
        """)
        return
    
    st.success(f"✅ Pipeline đã sẵn sàng! Đã load {len(models)} model(s)")
    
    # ==================== SIDEBAR ====================
    st.sidebar.header("📊 Thông tin")
    st.sidebar.info(f"""
    **Models đã load:**
    {', '.join(models.keys())}
    
    **Pipeline tự động:**
    1. Extract size features
    2. Create physical features
    3. Create price features
    4. Encode categorical
    5. Scale features
    
    **Genres**: {len(genre_names)}
    """)
    
    # Chọn phương pháp ensemble (nếu có > 1 model)
    ensemble_method = None
    if len(models) > 1:
        st.sidebar.header("🎯 Ensemble Method")
        ensemble_method = st.sidebar.selectbox(
            "Chọn phương pháp kết hợp:",
            ["Show All (Hiện tất cả)", "Voting (Majority)", "Averaging Probability"],
            index=0
        )
    
    # ==================== INPUT SECTION ====================
    st.header("📝 Nhập thông tin sách (RAW)")
    
    tabs = st.tabs(["📝 Form Input", "📤 Upload CSV", "📋 Template"])
    
    # TAB 1: Form Input
    with tabs[0]:
        st.subheader("Nhập thông tin từng trường")
        st.info("💡 Nhập dữ liệu giống như khi crawl về (chưa xử lý)")
        
        with st.form("book_input_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                title = st.text_input("Tên sách", "Từ Tốt Đến Vĩ Đại - Jim Collins")
                author = st.text_input("Tác giả", "Jim Collins")
                publisher = st.text_input("Nhà xuất bản", "NXB Trẻ")
                supplier = st.text_input("Nhà cung cấp", "Nhã Nam")
                
            with col2:
                original_price = st.number_input("Giá gốc (VND)", min_value=0, value=150000, step=1000)
                pages = st.number_input("Số trang", min_value=1, value=300, step=1)
                weight = st.number_input("Trọng lượng (g)", min_value=0, value=400, step=10)
                publish_year = st.number_input("Năm xuất bản", min_value=1900, max_value=2026, value=2020)
            
            col3, col4 = st.columns(2)
            with col3:
                size = st.text_input("Kích thước", "20.5 x 14.5 x 2 cm")
                cover = st.selectbox("Loại bìa", ["Bìa mềm", "Bìa cứng", "Unknown"])
                language = st.text_input("Ngôn ngữ", "Tiếng Việt")
            
            with col4:
                sale_price = st.number_input("Giá bán (VND)", min_value=0, value=120000, step=1000)
                discount = st.number_input("% Giảm giá", min_value=0, max_value=100, value=20)
                url = st.text_input("URL", "https://www.fahasa.com/tu-tot-den-vi-dai-jim-collins-tai-ban-2021.html")
            
            submitted = st.form_submit_button("🚀 Dự đoán", use_container_width=True)
            
            if submitted:
                # Tạo DataFrame từ input
                input_data = {
                    'title': [title],
                    'author': [author],
                    'publisher': [publisher],
                    'supplier': [supplier],
                    'original_price': [original_price],
                    'sale_price': [sale_price],
                    'discount_percent': [discount],
                    'pages': [pages],
                    'weight': [weight],
                    'size': [size],
                    'cover': [cover],
                    'language': [language],
                    'publish_year': [publish_year],
                    'url': [url]
                }
                
                input_df = pd.DataFrame(input_data)
                
                # Predict
                predict_single(models, processor, input_df, genre_names, ensemble_method)
    
    # TAB 2: Upload CSV
    with tabs[1]:
        st.subheader("Upload file CSV (Raw format)")
        st.info("""
        **Format CSV yêu cầu:**
        - Có các cột: title, author, publisher, supplier, original_price, sale_price, 
          discount_percent, pages, weight, size, cover, language, publish_year, url
        - Dữ liệu RAW (chưa xử lý)
        """)
        
        uploaded_file = st.file_uploader("Chọn file CSV", type=['csv'])
        
        if uploaded_file is not None:
            try:
                df = pd.read_csv(uploaded_file)
                st.write(f"📊 Đã load {len(df)} samples")
                st.dataframe(df.head(), use_container_width=True)
                
                if st.button("🚀 Dự đoán Batch", type="primary", use_container_width=True):
                    predict_batch(models, processor, df, genre_names, ensemble_method)
            
            except Exception as e:
                st.error(f"❌ Lỗi đọc file: {str(e)}")
    
    # TAB 3: Template
    with tabs[2]:
        st.subheader("📥 Download Template CSV")
        
        # Tạo template với raw format
        template_data = {
            'title': ['Phút Nhìn Lại Mình - One Minute For Yourself'],
            'author': ['Spencer Johnson, M D'],
            'publisher': ['NXB Tổng Hợp TPHCM'],
            'supplier': ['FIRST NEWS'],
            'original_price': [78000],
            'sale_price': [56940],
            'discount_percent': [27],
            'pages': [192],
            'weight': [200],
            'size': ['20.5 x 13 x 0.6 cm'],
            'cover': ['Bìa mềm'],
            'language': ['Tiếng Việt'],
            'publish_year': [2022],
            'url': ['https://www.fahasa.com/phut-nhin-lai-minh-one-minute-for-yourself.html?fhs_campaign=CATEGORY']
        }
        
        template_df = pd.DataFrame(template_data)
        
        st.write("**Các cột cần có:**")
        for i, col in enumerate(template_df.columns, 1):
            st.write(f"{i}. `{col}`")
        
        csv = template_df.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Template CSV",
            data=csv,
            file_name="raw_input_template.csv",
            mime="text/csv"
        )

# ==================== PREDICTION FUNCTIONS ====================
def predict_single(models, processor, raw_df, genre_names, ensemble_method=None):
    """Dự đoán cho 1 sample với nhiều models"""
    try:
        st.markdown("---")
        st.header("🔄 Xử lý qua Pipeline...")
        
        # Show progress
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Step 1-4: Process
        status_text.text("1/6: Processing through pipeline...")
        progress_bar.progress(50)
        processed_df = processor.process(raw_df.copy())
        
        # Step 5: Predict với TẤT CẢ models
        status_text.text("5/6: Making predictions with all models...")
        progress_bar.progress(83)
        
        all_predictions = {}
        all_probas = {}
        
        for model_name, model in models.items():
            try:
                pred = model.predict(processed_df)[0]
                proba = model.predict_proba(processed_df)[0]
                all_predictions[model_name] = pred
                all_probas[model_name] = proba
            except Exception as e:
                st.warning(f"⚠️ {model_name} lỗi: {str(e)}")
        
        # Step 6: Done
        status_text.text("6/6: Done!")
        progress_bar.progress(100)
        
        # Clear progress
        import time
        time.sleep(0.5)
        progress_bar.empty()
        status_text.empty()
        
        # ==================== HIỂN THỊ KẾT QUẢ ====================
        st.success("✅ Dự đoán hoàn thành!")
        
        # Nếu chỉ có 1 model hoặc chọn "Show All"
        if len(models) == 1 or ensemble_method == "Show All (Hiện tất cả)":
            st.header("📊 Kết quả từng Model")
            
            for model_name, pred in all_predictions.items():
                st.subheader(f"🔹 {model_name}")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    genre_name = processor.encoders['genre'].classes_[pred]
                    st.metric("🎯 Thể loại dự đoán", genre_name)
                
                with col2:
                    confidence = max(all_probas[model_name]) * 100
                    st.metric("📊 Độ tin cậy", f"{confidence:.2f}%")
                
                # Top 3 predictions cho model này
                with st.expander(f"📊 Top 3 predictions - {model_name}"):
                    proba = all_probas[model_name]
                    top_3_idx = np.argsort(proba)[-3:][::-1]
                    
                    for i, idx in enumerate(top_3_idx, 1):
                        genre = processor.encoders['genre'].classes_[idx]
                        prob = proba[idx] * 100
                        st.write(f"{i}. **{genre}**: {prob:.2f}%")
                
                st.markdown("---")
        
        # Nếu có nhiều models và chọn ensemble
        if len(models) > 1 and ensemble_method in ["Voting (Majority)", "Averaging Probability"]:
            st.header("🎯 Kết quả Ensemble")
            
            if ensemble_method == "Voting (Majority)":
                # Voting: Lấy class được vote nhiều nhất
                votes = list(all_predictions.values())
                unique, counts = np.unique(votes, return_counts=True)
                final_pred = unique[np.argmax(counts)]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    genre_name = processor.encoders['genre'].classes_[final_pred]
                    st.metric("🎯 Thể loại (Voting)", genre_name)
                
                with col2:
                    vote_pct = (max(counts) / len(votes)) * 100
                    st.metric("📊 Số vote", f"{max(counts)}/{len(votes)} ({vote_pct:.1f}%)")
                
                # Hiển thị chi tiết votes
                with st.expander("🗳️ Chi tiết votes"):
                    for model_name, pred in all_predictions.items():
                        genre = processor.encoders['genre'].classes_[pred]
                        marker = "✅" if pred == final_pred else "❌"
                        st.write(f"{marker} **{model_name}**: {genre}")
            
            elif ensemble_method == "Averaging Probability":
                # Averaging: Trung bình xác suất
                avg_proba = np.mean(list(all_probas.values()), axis=0)
                final_pred = np.argmax(avg_proba)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    genre_name = processor.encoders['genre'].classes_[final_pred]
                    st.metric("🎯 Thể loại (Avg Prob)", genre_name)
                
                with col2:
                    confidence = max(avg_proba) * 100
                    st.metric("📊 Độ tin cậy TB", f"{confidence:.2f}%")
                
                # Top 3 từ averaging
                with st.expander("📊 Top 3 predictions (Averaged)"):
                    top_3_idx = np.argsort(avg_proba)[-3:][::-1]
                    
                    for i, idx in enumerate(top_3_idx, 1):
                        genre = processor.encoders['genre'].classes_[idx]
                        prob = avg_proba[idx] * 100
                        st.write(f"{i}. **{genre}**: {prob:.2f}%")
                
                # Visualization
                import matplotlib.pyplot as plt
                fig, ax = plt.subplots(figsize=(10, 6))
                
                proba_df = pd.DataFrame({
                    'Thể loại': [processor.encoders['genre'].classes_[i] for i in range(len(avg_proba))],
                    'Xác suất': avg_proba
                }).sort_values('Xác suất', ascending=False).head(10)
                
                ax.barh(proba_df['Thể loại'], proba_df['Xác suất'], color='skyblue')
                ax.set_xlabel('Xác suất trung bình')
                ax.set_title('Top 10 Thể loại (Averaged Probability)')
                ax.set_xlim([0, 1])
                plt.tight_layout()
                st.pyplot(fig)
        
        # Show processed features (debug)
        with st.expander("🔍 Xem features đã xử lý"):
            st.dataframe(processed_df, use_container_width=True)
        
    except Exception as e:
        st.error(f"❌ Lỗi khi dự đoán: {str(e)}")
        st.exception(e)

def predict_batch(models, processor, raw_df, genre_names, ensemble_method=None):
    """Dự đoán cho nhiều samples với nhiều models"""
    try:
        st.markdown("---")
        st.header("🔄 Xử lý Batch qua Pipeline...")
        
        with st.spinner(f'Đang xử lý {len(raw_df)} samples...'):
            # Process qua pipeline
            processed_df = processor.process(raw_df.copy())
            
            # Predict với TẤT CẢ models
            all_predictions = {}
            all_probas = {}
            
            for model_name, model in models.items():
                try:
                    preds = model.predict(processed_df)
                    probas = model.predict_proba(processed_df)
                    all_predictions[model_name] = preds
                    all_probas[model_name] = probas
                except Exception as e:
                    st.warning(f"⚠️ {model_name} lỗi: {str(e)}")
        
        st.success(f"✅ Đã dự đoán {len(raw_df)} samples với {len(models)} model(s)!")
        
        # ==================== TẠO RESULT DATAFRAME ====================
        result_df = raw_df.copy()
        
        # Nếu chỉ có 1 model hoặc Show All
        if len(models) == 1 or ensemble_method == "Show All (Hiện tất cả)":
            # Thêm kết quả từng model vào DataFrame
            for model_name, preds in all_predictions.items():
                probas = all_probas[model_name]
                result_df[f'{model_name}_class'] = preds
                result_df[f'{model_name}_genre'] = [processor.encoders['genre'].classes_[p] for p in preds]
                result_df[f'{model_name}_confidence'] = [max(p) for p in probas]
        
        # Nếu có ensemble
        if len(models) > 1:
            if ensemble_method == "Voting (Majority)":
                # Voting cho từng sample
                ensemble_preds = []
                for i in range(len(raw_df)):
                    votes = [all_predictions[m][i] for m in models.keys()]
                    unique, counts = np.unique(votes, return_counts=True)
                    ensemble_preds.append(unique[np.argmax(counts)])
                
                result_df['ensemble_class'] = ensemble_preds
                result_df['ensemble_genre'] = [processor.encoders['genre'].classes_[p] for p in ensemble_preds]
            
            elif ensemble_method == "Averaging Probability":
                # Averaging cho từng sample
                ensemble_preds = []
                ensemble_confs = []
                
                for i in range(len(raw_df)):
                    probas = [all_probas[m][i] for m in models.keys()]
                    avg_proba = np.mean(probas, axis=0)
                    pred = np.argmax(avg_proba)
                    ensemble_preds.append(pred)
                    ensemble_confs.append(max(avg_proba))
                
                result_df['ensemble_class'] = ensemble_preds
                result_df['ensemble_genre'] = [processor.encoders['genre'].classes_[p] for p in ensemble_preds]
                result_df['ensemble_confidence'] = ensemble_confs
        
        # ==================== SUMMARY ====================
        st.subheader("📊 Summary")
        
        cols = st.columns(len(models) + 1)
        
        cols[0].metric("Tổng samples", len(result_df))
        
        for idx, model_name in enumerate(models.keys(), 1):
            if f'{model_name}_confidence' in result_df.columns:
                avg_conf = result_df[f'{model_name}_confidence'].mean() * 100
                cols[idx].metric(f"{model_name}", f"{avg_conf:.2f}%")
        
        # ==================== SHOW RESULTS ====================
        st.subheader("📊 Kết quả dự đoán")
        st.dataframe(result_df, use_container_width=True, height=400)
        
        # ==================== VISUALIZATION ====================
        if len(models) > 1 and ensemble_method != "Show All (Hiện tất cả)":
            st.subheader("📊 So sánh Models")
            
            import matplotlib.pyplot as plt
            fig, axes = plt.subplots(1, len(models) + 1, figsize=(5 * (len(models) + 1), 6))
            
            # Plot cho từng model
            for idx, model_name in enumerate(models.keys()):
                if f'{model_name}_class' in result_df.columns:
                    counts = result_df[f'{model_name}_class'].value_counts()
                    axes[idx].bar(range(len(counts)), counts.values, color='skyblue')
                    axes[idx].set_title(f'{model_name}')
                    axes[idx].set_xlabel('Class')
                    axes[idx].set_ylabel('Count')
            
            # Plot ensemble
            if 'ensemble_class' in result_df.columns:
                counts = result_df['ensemble_class'].value_counts()
                axes[-1].bar(range(len(counts)), counts.values, color='lightcoral')
                axes[-1].set_title('Ensemble')
                axes[-1].set_xlabel('Class')
                axes[-1].set_ylabel('Count')
            
            plt.tight_layout()
            st.pyplot(fig)
        
        # ==================== DOWNLOAD ====================
        csv = result_df.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Kết quả CSV",
            data=csv,
            file_name="prediction_results_multi_models.csv",
            mime="text/csv"
        )
        
    except Exception as e:
        st.error(f"❌ Lỗi khi dự đoán batch: {str(e)}")
        st.exception(e)

# ==================== RUN APP ====================
if __name__ == "__main__":
    main()
