# Document Extraction MVP

Giải pháp .NET full-stack để tải lên tài liệu PDF/Word, trích xuất dữ liệu có cấu trúc bằng AI, và tự động điền form web với thông tin đề tài nghiên cứu tiếng Việt.

## 🎯 Tính năng

- **Tải lên file**: Hỗ trợ file PDF và DOCX
- **Trích xuất văn bản**: 
  - PDF: Sử dụng UglyToad.PdfPig
  - DOCX: Sử dụng OpenXML SDK
- **Trích xuất bằng AI**: Hỗ trợ nhiều LLM backend:
  - **OpenRouter** (Demo - Qwen3-4B Free, KHUYẾN NGHỊ)
  - **Ollama** (Offline - Qwen3-4B, Miễn phí, cần cài đặt)
  - **Groq** (Fallback/Optional)
  - OpenAI API
  - Azure OpenAI
- **Tự động điền form**: JavaScript auto-fill với modal xem trước
- **Ghi log audit**: SQL Server database
- **Hỗ trợ tiếng Việt**: Chuẩn hóa văn bản tiếng Việt, so khớp fuzzy

## 📋 Yêu cầu

- .NET 9 SDK
- **SQL Server** (LocalDB, Express, hoặc Full)
- **OpenRouter API Key** (cho demo online) HOẶC **Ollama** (cho offline)

## 🚀 Cài đặt LLM

### Option 1: OpenRouter (Demo - Qwen3-4B Free, KHUYẾN NGHỊ)

**Ưu điểm**: Không cần cài đặt, Qwen3-4B miễn phí, nhanh, ổn định JSON

1. Đăng ký tài khoản tại [https://openrouter.ai](https://openrouter.ai)
2. Tạo API Key
3. Cấu hình:
```bash
OPENROUTER__APIKEY=sk-or-your-api-key-here
OPENROUTER__MODEL=qwen/qwen3-4b-04-28:free
LLMMODE__MODE=demo
```

### Option 2: Ollama (Offline - Qwen3-4B, Miễn phí)

**Khuyến nghị**: Qwen3-4B - Model nhỏ gọn, hiệu suất tốt cho tiếng Việt, ổn định JSON

### Bước 1: Tải Ollama
Truy cập [https://ollama.ai](https://ollama.ai) và tải Ollama cho hệ điều hành của bạn.

### Bước 2: Tải model
```bash
# Khuyến nghị cho tiếng Việt (nhỏ gọn, nhanh, ổn định JSON)
ollama pull qwen3:4b

# Hoặc các model khác
ollama pull qwen2.5
ollama pull llama3.2
```

### Bước 3: Cấu hình
```bash
OLLAMA__ENDPOINT=http://localhost:11434
OLLAMA__MODEL=qwen3:4b
LLMMODE__MODE=offline
```

Ollama sẽ chạy tại `http://localhost:11434` mặc định.

### Option 3: Groq (Fallback/Optional)

Groq hiện là fallback/optional. Ưu tiên sử dụng OpenRouter cho demo.

1. Đăng ký tài khoản tại [https://console.groq.com](https://console.groq.com)
2. Tạo API Key
3. Cấu hình:
```bash
GROQ__APIKEY=gsk_your-api-key-here
GROQ__MODEL=llama-3.1-8b-instant
```

## 🗄️ Cài đặt SQL Server

### Option 1: SQL Server Developer (Miễn phí)
1. Tải SQL Server Developer từ [Microsoft](https://www.microsoft.com/sql-server/sql-server-downloads)
2. Cài đặt với cấu hình mặc định
3. Enable TCP/IP trong SQL Server Configuration Manager

### Option 2: SQL Server Express (Miễn phí)
```bash
# Sử dụng Docker
docker run -e "ACCEPT_EULA=Y" -e "SA_PASSWORD=YourStrong@Password" \
   -p 1433:1433 --name sqlserver \
   -d mcr.microsoft.com/mssql/server:2022-latest
```

### Option 3: LocalDB (Đi kèm Visual Studio)
```bash
# Connection string cho LocalDB
Server=(localdb)\\MSSQLLocalDB;Database=DocumentExtractionDB;Integrated Security=True
```

### Tạo Database
Database sẽ tự động được tạo khi chạy ứng dụng lần đầu. Hoặc tạo thủ công:
```sql
CREATE DATABASE DocumentExtractionDB;
```

## ⚙️ Cấu hình

### Biến môi trường

Thiết lập các biến môi trường sau:

```bash
# OpenRouter (Demo - Qwen3-4B Free, KHUYẾN NGHỊ)
OPENROUTER__APIKEY=sk-or-your-api-key-here
OPENROUTER__BASEURL=https://openrouter.ai/api/v1
OPENROUTER__MODEL=qwen/qwen3-4b-04-28:free

# Ollama (Offline, miễn phí - KHUYẾN NGHỊ)
OLLAMA__ENDPOINT=http://localhost:11434
OLLAMA__MODEL=qwen3:4b

# SQL Server Connection String
ConnectionStrings__AuditDatabase=Server=localhost,1433;Database=DocumentExtractionDB;User Id=sa;Password=YourStrong@Password;TrustServerCertificate=True

# Hoặc OpenAI
OPENAI__APIKEY=your-openai-api-key
OPENAI__MODEL=gpt-4o-mini

# Hoặc Azure OpenAI
AZUREOPENAI__APIKEY=your-azure-key
AZUREOPENAI__ENDPOINT=https://your-resource.openai.azure.com/
AZUREOPENAI__DEPLOYMENTNAME=gpt-4o-mini
```

### appsettings.json

Cũng có thể cấu hình trong `Server/appsettings.json`:

```json
{
  "OpenRouter": {
    "ApiKey": "",
    "BaseUrl": "https://openrouter.ai/api/v1",
    "Model": "qwen/qwen3-4b-04-28:free"
  },
  "Ollama": {
    "Endpoint": "http://localhost:11434",
    "Model": "qwen3:4b"
  },
  "FileUpload": {
    "MaxFileSizeMB": 50,
    "AllowedExtensions": [".pdf", ".docx", ".doc"],
    "UploadDirectory": "uploads"
  }
}
```

## 🏃 Chạy ứng dụng

### Sử dụng .NET CLI

```bash
cd DocumentExtractionMVP/Server
dotnet restore
dotnet run
```

Ứng dụng sẽ chạy tại:
- **Web UI**: http://localhost:5000 (hoặc port được cấu hình)
- **Swagger API**: http://localhost:5000/swagger

### Sử dụng Visual Studio

1. Mở `DocumentExtractionMVP.sln`
2. Đặt `Server` làm startup project
3. Nhấn F5 để chạy

### Sử dụng Docker

```bash
# Build và chạy với docker-compose
docker-compose up -d

# Hoặc build thủ công
docker build -t document-extraction-mvp .
docker run -p 8080:80 \
  -e OLLAMA__ENDPOINT=http://host.docker.internal:11434 \
  -e OLLAMA__MODEL=qwen2.5 \
  document-extraction-mvp
```

## 📁 Cấu trúc dự án

```
DocumentExtractionMVP/
├── Core/                          # Models và interfaces chung
│   ├── Models/
│   │   ├── ExtractionResult.cs    # Models dữ liệu trích xuất
│   │   └── ApiModels.cs           # Models request/response API
│   └── Interfaces/
│       └── IServices.cs           # Interfaces cho services
│
├── Server/                        # ASP.NET Core Web API
│   ├── Controllers/
│   │   ├── FilesController.cs     # Endpoint upload file
│   │   └── ExtractionController.cs # Endpoint trích xuất
│   ├── Services/
│   │   ├── UploadService.cs       # Xử lý upload file
│   │   ├── TextExtractionService.cs # Trích xuất text PDF/DOCX
│   │   ├── LlmExtractionService.cs  # Trích xuất bằng LLM
│   │   └── AuditService.cs        # Ghi log audit
│   ├── Data/
│   │   └── AuditDbContext.cs      # SQLite EF Core context
│   ├── Configuration/
│   │   └── Settings.cs            # Các class cấu hình
│   └── wwwroot/
│       ├── index.html             # Demo UI
│       ├── css/styles.css         # Styling
│       └── js/autofill.js         # Logic auto-fill
│
├── Tests/                         # Unit tests
│   ├── NormalizationTests.cs      # Tests chuẩn hóa text
│   └── Fixtures/
│       └── SampleDocuments.cs     # Test fixtures
│
├── README.md                      # Tài liệu này
├── PROGRESS.md                    # Tiến độ phát triển
├── Dockerfile                     # Docker deployment
├── docker-compose.yml             # Docker Compose
├── .env.example                   # Template biến môi trường
└── .gitignore
```

## 🔌 API Endpoints

### POST /api/files/upload

Tải lên file và tùy chọn trích xuất text.

**Request**: `multipart/form-data`
- `file`: File cần upload (PDF hoặc DOCX)
- `extractText` (query): Có trích xuất text ngay không (mặc định: true)

**Response**:
```json
{
  "fileId": "abc123",
  "fileName": "document.pdf",
  "fileType": "application/pdf",
  "fileSize": 12345,
  "extractedText": "...",
  "warning": null
}
```

### POST /api/extraction/parse

Phân tích tài liệu và trích xuất dữ liệu có cấu trúc.

**Request**:
```json
{
  "fileId": "abc123",
  "rawText": null
}
```

**Response**:
```json
{
  "data": {
    "ThongTinChung": {
      "tenDeTai": "Nghiên cứu AI",
      "maSo": "DT.2024.001",
      "kinhPhi": {
        "nganSachSNKH": 150.5,
        "tong": 225.5
      }
    },
    "DeXuatXetDuyet": { ... },
    "DGNTCoSo": { ... },
    "ThongTinTrienKhai": { ... }
  },
  "confidence": 0.85,
  "warnings": [],
  "rawText": "..."
}
```

### GET /api/extraction/logs

Lấy audit logs gần đây.

## 📝 JSON Schema

Kết quả trích xuất tuân theo schema JSON nghiêm ngặt:

```json
{
  "ThongTinChung": {
    "tenDeTai": null,
    "maSo": null,
    "loaiHinh": null,
    "tuThangNam": null,
    "denThangNam": null,
    "thoiGianThucHienThang": null,
    "capQuanLy": null,
    "phanLoai": null,
    "chuongTrinhDeAn": null,
    "phanLoaiDoiTuongNghienCuu": null,
    "hinhThuc": null,
    "linhVucKhoaHoc": null,
    "tinhTrang": null,
    "trangThai": null,
    "kinhPhi": {
      "nganSachSNKH": null,
      "nguonTuCo": null,
      "nguonKhac": null,
      "tong": null
    }
  },
  "DeXuatXetDuyet": { ... },
  "DGNTCoSo": { ... },
  "ThongTinTrienKhai": {
    "phanBoKinhPhi": []
  }
}
```

## 🔧 Tích hợp với site hiện có

### Tích hợp JavaScript

Thêm vào site hiện có:

```html
<!-- Include script auto-fill -->
<script src="path/to/autofill.js"></script>

<!-- Thêm nút auto-fill -->
<button id="autoFillBtn" onclick="triggerAutoFill()">Auto-fill từ File</button>
```

### Tích hợp API

```javascript
// Upload và parse tài liệu
async function extractFromDocument(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    // Upload
    const uploadRes = await fetch('/api/files/upload', {
        method: 'POST',
        body: formData
    });
    const { fileId } = await uploadRes.json();
    
    // Parse
    const parseRes = await fetch('/api/extraction/parse', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ fileId })
    });
    
    return await parseRes.json();
}
```

### Mapping trường form

Auto-fill sử dụng thuộc tính `data-path` để map JSON fields với form inputs:

```html
<input type="text" id="tenDeTai" data-path="ThongTinChung.tenDeTai">
<select id="loaiHinh" data-path="ThongTinChung.loaiHinh">
    <option value="">-- Chọn --</option>
    <option value="Đề tài nghiên cứu khoa học">Đề tài nghiên cứu khoa học</option>
</select>
```

## 🧪 Chạy Tests

```bash
cd DocumentExtractionMVP/Tests
dotnet test
```

## ⚠️ Hạn chế

- **Định dạng DOC**: Không hỗ trợ trực tiếp. Cần chuyển đổi sang DOCX.
- **PDF dạng ảnh**: Có thể cần Azure Document Intelligence cho OCR
- **File lớn**: Giới hạn mặc định là 50MB
- **Rate limits**: OpenAI API có giới hạn; cân nhắc dùng Ollama cho production

## 🔒 Bảo mật

- Validate loại file khi upload
- Sanitize text trích xuất trước khi hiển thị
- Lưu API keys an toàn (khuyến nghị Azure Key Vault)
- Bật HTTPS trong production
- Cân nhắc authentication cho API

## 📄 License

MIT License

## 🤝 Đóng góp

1. Fork repository
2. Tạo feature branch
3. Commit thay đổi
4. Push lên branch
5. Tạo Pull Request
