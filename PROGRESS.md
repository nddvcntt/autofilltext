# PROGRESS.md - Tiến độ phát triển Document Extraction MVP

File này ghi lại những gì đã làm để task sau có thể kế thừa và tiếp tục phát triển.

---

## 📅 Ngày tạo: 2026-02-25

## ✅ Đã hoàn thành

### 1. Cấu trúc Solution
- [x] Tạo solution `DocumentExtractionMVP.sln` với 4 project:
  - `Core`: Models và interfaces chung
  - `Server`: ASP.NET Core Web API (.NET 9)
  - `Tests`: Unit tests (xUnit)
- [x] Cấu hình Dockerfile và docker-compose.yml
- [x] Tạo .gitignore, .env.example

### 2. Core Layer (`Core/`)
- [x] **Models/ExtractionResult.cs**: Data models cho JSON schema
  - `ExtractionData`: Root object
  - `ThongTinChung`: Thông tin chung đề tài
  - `DeXuatXetDuyet`: Đề xuất xét duyệt
  - `DGNTCoSo`: Đánh giá nghiệm thu cơ sở
  - `ThongTinTrienKhai`: Thông tin triển khai
  - `KinhPhi`, `BienBan`, `PhanBoKinhPhi`: Nested models

- [x] **Models/ApiModels.cs**: API request/response models
  - `UploadResponse`: Response từ upload endpoint
  - `ParseRequest`: Request cho parse endpoint
  - `ParseResponse`: Response với data, confidence, warnings
  - `FileInfo`: Thông tin file đã upload
  - `AuditLogEntry`: Entry log audit

- [x] **Interfaces/IServices.cs**: Service interfaces
  - `IUploadService`: Upload file
  - `ITextExtractionService`: Trích xuất text
  - `ILlmExtractionService`: Trích xuất bằng LLM
  - `IAuditService`: Ghi log audit

### 3. Server Layer (`Server/`)

#### Configuration
- [x] **Configuration/Settings.cs**: Settings classes
  - `FileUploadSettings`: Cấu hình upload
  - `OpenAISettings`: Cấu hình OpenAI
  - `AzureOpenAISettings`: Cấu hình Azure OpenAI
  - `OllamaSettings`: Cấu hình Ollama (offline, miễn phí)
  - `AzureDocumentIntelligenceSettings`: Cấu hình Azure DI

#### Services
- [x] **Services/UploadService.cs**: Xử lý upload file
  - Validate extension (.pdf, .docx, .doc)
  - Validate size (max 50MB)
  - Lưu file vào thư mục uploads
  - Trả về FileInfo với fileId

- [x] **Services/TextExtractionService.cs**: Trích xuất text
  - PDF: Sử dụng UglyToad.PdfPig
  - DOCX: Sử dụng DocumentFormat.OpenXml
  - DOC: Trả về warning (không hỗ trợ)
  - Hỗ trợ trích xuất từ tables trong DOCX

- [x] **Services/LlmExtractionService.cs**: Trích xuất bằng LLM
  - **Hỗ trợ 4 backend LLM**:
    1. **Groq** (Demo mode - online miễn phí)
    2. **Ollama** (Offline mode - offline, miễn phí)
    3. Azure OpenAI
    4. OpenAI
  - Chế độ Demo/Offline có thể chuyển đổi
  - System prompt tiếng Việt chi tiết
  - Parse JSON response với validation
  - Tính confidence score
  - Xử lý markdown code blocks

- [x] **Services/AuditService.cs**: Ghi log audit
  - Log operations vào SQLite
  - Query recent logs

#### Data
- [x] **Data/AuditDbContext.cs**: EF Core SQL Server context
  - Table AuditLogs
  - Indexes cho Timestamp và Operation

#### Controllers
- [x] **Controllers/FilesController.cs**: File endpoints
  - `POST /api/files/upload`: Upload file
  - `GET /api/files/{fileId}`: Get file info
  - `GET /api/files/{fileId}/text`: Get extracted text

- [x] **Controllers/ExtractionController.cs**: Extraction endpoints
  - `POST /api/extraction/parse`: Parse và extract
  - `GET /api/extraction/logs`: Get audit logs

#### Frontend (wwwroot)
- [x] **index.html**: Demo UI với 4 tabs
  - Tab 1: Thông tin chung đề tài
  - Tab 2: Đề xuất, xét duyệt
  - Tab 3: DGNT cơ sở
  - Tab 4: Thông tin triển khai
  - Form fields với `data-path` attributes
  - Review modal

- [x] **css/styles.css**: Styling responsive
  - Modern gradient design
  - Drag & drop upload area
  - Tab navigation
  - Form grid layout
  - Modal styling
  - Highlight animation

- [x] **js/autofill.js**: Auto-fill logic
  - File upload với drag & drop
  - API calls (upload, parse)
  - Vietnamese text normalization
  - Fuzzy matching cho select options
  - Review modal với table
  - Apply data to form
  - Dynamic PhanBoKinhPhi items
  - Kinh phi calculation

### 4. Tests (`Tests/`)
- [x] **Tests.csproj**: Project file với xUnit, Moq, FluentAssertions
- [x] **NormalizationTests.cs**: Unit tests
  - Vietnamese normalization tests
  - Similarity calculation tests
  - JSON deserialization tests
  - Date format validation tests
- [x] **Fixtures/SampleDocuments.cs**: Test fixtures
  - Sample Vietnamese document text
  - Expected extraction JSON

### 5. Documentation
- [x] **README.md**: Tài liệu tiếng Việt đầy đủ
- [x] **.env.example**: Template biến môi trường
- [x] **Dockerfile**: Docker build
- [x] **docker-compose.yml**: Docker compose config

---

## 🏗️ Kiến trúc

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │   Upload    │  │   Review    │  │    Auto-fill Form   │  │
│  │   (JS)      │──│   Modal     │──│    (JS mapping)     │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                        API Layer                             │
│  ┌─────────────────────┐    ┌─────────────────────────┐    │
│  │  FilesController    │    │  ExtractionController   │    │
│  │  POST /upload       │    │  POST /parse            │    │
│  └─────────────────────┘    └─────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Service Layer                           │
│  ┌─────────────┐  ┌─────────────────┐  ┌───────────────┐   │
│  │   Upload    │  │ TextExtraction  │  │  LlmExtract   │   │
│  │   Service   │  │    Service      │  │   Service     │   │
│  └─────────────┘  └─────────────────┘  └───────────────┘   │
│                              │              │               │
│                              ▼              ▼               │
│                    ┌─────────────────────────────┐          │
│                    │  PdfPig  │  OpenXML  │ LLM  │          │
│                    │  (PDF)   │  (DOCX)   │(Ollama)│         │
│                    └─────────────────────────────┘          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       Data Layer                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              AuditDbContext (SQLite)                 │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | ASP.NET Core 9.0 |
| PDF Extraction | UglyToad.PdfPig 0.1.8 |
| DOCX Extraction | DocumentFormat.OpenXml 3.1.0 |
| LLM (Offline) | Ollama (qwen2.5, llama3.2, etc.) |
| LLM (Cloud) | OpenAI / Azure OpenAI |
| Database | SQL Server (EF Core 9.0) |
| Testing | xUnit, Moq, FluentAssertions |
| Frontend | Vanilla JS, CSS3 |

---

## 📋 Việc cần làm tiếp theo

### Cải thiện ưu tiên cao
1. [ ] **Cải thiện prompt LLM**: Tối ưu prompt cho tiếng Việt tốt hơn
2. [ ] **Thêm validation**: Validate extracted data trước khi apply
3. [ ] **Error handling**: Xử lý lỗi chi tiết hơn trên UI
4. [ ] **Loading states**: Thêm progress indicator chi tiết

### Tính năng mới
1. [ ] **Batch processing**: Xử lý nhiều file cùng lúc
2. [ ] **Export**: Export data ra Excel/PDF
3. [ ] **History**: Lưu lịch sử extraction
4. [ ] **Template matching**: Match document với template
5. [ ] **OCR cho PDF ảnh**: Tích hợp Azure Document Intelligence

### Cải thiện kỹ thuật
1. [ ] **Caching**: Cache extracted text
2. [ ] **Rate limiting**: Thêm rate limiting cho API
3. [ ] **Authentication**: Thêm JWT authentication
4. [ ] **Logging**: Cải thiện structured logging
5. [ ] **Monitoring**: Thêm health checks và metrics

---

## 🐛 Known Issues

1. **DOC format**: Không hỗ trợ, cần convert sang DOCX
2. **PDF ảnh**: PdfPig không OCR, cần Azure DI
3. **Large files**: Có thể timeout với file lớn
4. **Ollama connection**: Cần đảm bảo Ollama đang chạy

---

## 📝 Notes

### Chạy Ollama
```bash
# Cài đặt Ollama từ https://ollama.ai
# Khuyến nghị: Qwen 3-4b Instruct (nhỏ gọn, tốt cho tiếng Việt)
ollama pull qwen3-4b-instruct
ollama serve
```

### Chạy ứng dụng
```bash
cd DocumentExtractionMVP/Server
dotnet run
```

### Test
```bash
cd DocumentExtractionMVP/Tests
dotnet test
```

---

## 👥 Contributors

- Initial development: AI Assistant

---

*Cập nhật lần cuối: 2026-02-25*
