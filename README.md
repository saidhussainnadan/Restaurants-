# Restaurant WhatsApp AI 🤖🍽️

A dynamic multi-tenant restaurant ordering system powered by AI and WhatsApp. Customers can order food via WhatsApp messages (text or voice) in **English** or **Roman Urdu**, while restaurant owners manage everything through a web dashboard.

## Features

- **Multi-Tenant Architecture**: One system, unlimited restaurants
- **AI-Powered Conversations**: Ollama Qwen handles natural conversations
- **WhatsApp Integration**: Meta Cloud API for messaging
- **Voice Support**: Speech-to-Text (Whisper) and Text-to-Speech (Piper)
- **Payment Integration**: JazzCash, EasyPaisa, Cash on Delivery
- **Role-Based Dashboard**: Admin + Restaurant Owner views
- **Roman Urdu + English**: Automatic language detection

## Project Structure

```
restaurant_whatsapp_ai/
├── main.py                     # FastAPI application entry
├── run.py                      # Setup & run script
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables
│
├── backend/
│   ├── routes/
│   │   ├── auth.py            # JWT authentication
│   │   ├── restaurants.py     # Restaurant CRUD
│   │   ├── menu.py            # Menu item CRUD
│   │   ├── orders.py          # Order management
│   │   └── whatsapp.py        # WhatsApp webhook
│   ├── services/
│   │   ├── auth_service.py    # Password hashing, JWT
│   │   ├── session_manager.py # Redis conversation state
│   │   ├── payment_service.py # JazzCash/EasyPaisa
│   │   ├── whatsapp_service.py # Meta Cloud API
│   │   └── voice_service.py   # STT/TTS processing
│   └── schemas.py             # Pydantic models
│
├── ai_agent/
│   └── agent.py               # Ollama Qwen integration
│
├── database/
│   ├── models.py              # SQLAlchemy ORM models
│   └── seed.py                # Sample data
│
├── dashboard/
│   └── index.html             # Admin/Restaurant dashboard
│
└── config/
    └── __init__.py
```

## Quick Start

### 1. Prerequisites

- Python 3.9+
- Redis (optional, for session caching)
- Ollama with Qwen model installed
- Meta WhatsApp Business API credentials

### 2. Install & Run

```bash
cd restaurant_whatsapp_ai

# Install dependencies
pip install -r requirements.txt

# Setup database with sample data
python database/seed.py

# Start the server
python main.py
```

Or use the all-in-one script:
```bash
python run.py
```

### 3. Access

- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Dashboard**: Open `dashboard/index.html` in browser

## Default Login Credentials

| Role      | Username      | Password    |
|-----------|---------------|-------------|
| Admin     | admin         | admin123    |
| Owner     | karachifoods  | password123 |

## API Endpoints

### Authentication
- `POST /api/auth/login` - Login and get JWT token
- `POST /api/auth/register` - Register new user (Admin only)
- `GET /api/auth/me` - Get current user info

### Restaurants
- `POST /api/restaurants/` - Create restaurant (Admin)
- `GET /api/restaurants/` - List restaurants
- `GET /api/restaurants/{id}` - Get restaurant details
- `PATCH /api/restaurants/{id}` - Update restaurant
- `DELETE /api/restaurants/{id}` - Delete restaurant

### Menu
- `POST /api/menu/{restaurant_id}` - Add menu item
- `GET /api/menu/{restaurant_id}` - Get menu (public)
- `PATCH /api/menu/{restaurant_id}/{item_id}` - Update item
- `DELETE /api/menu/{restaurant_id}/{item_id}` - Delete item

### Orders
- `POST /api/orders/` - Create order
- `GET /api/orders/` - List orders
- `GET /api/orders/{id}` - Get order details
- `PATCH /api/orders/{id}/status` - Update order status
- `POST /api/orders/{id}/payment/callback` - Payment webhook

### WhatsApp
- `GET /api/whatsapp/webhook` - Verify webhook (Meta)
- `POST /api/whatsapp/webhook` - Receive messages

## Configuration

Edit `.env` file:

```env
# Database
DATABASE_URL=sqlite:///./restaurant_ai.db

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
SECRET_KEY=your-super-secret-key

# Ollama AI
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen:14b

# Meta WhatsApp
META_ACCESS_TOKEN=your-meta-access-token
META_PHONE_NUMBER_ID=your-phone-number-id

# Payments
JAZZCASH_MERCHANT_ID=your-merchant-id
JAZZCASH_PASSWORD=your-password
EASYPAISA_STORE_ID=your-store-id
EASYPAISA_HASH_KEY=your-hash-key
```

## AI Conversation Flow

1. **Greeting** → Customer sends message
2. **Menu Display** → AI shows available items
3. **Ordering** → Customer selects items
4. **Delivery/Pickup** → Customer chooses type
5. **Payment** → JazzCash/EasyPaisa/COD
6. **Confirmation** → Order confirmed + tracking
7. **Status Updates** → Real-time order updates

## Tech Stack

| Component        | Technology          |
|------------------|---------------------|
| Backend          | FastAPI (Python)    |
| Database         | SQLite / PostgreSQL |
| Cache            | Redis               |
| AI Model         | Ollama (Qwen 14B)   |
| WhatsApp         | Meta Cloud API      |
| Auth             | JWT + bcrypt        |
| Voice STT        | OpenAI Whisper      |
| Voice TTS        | Piper TTS           |
| Dashboard        | HTML/Tailwind/JS    |

## License

MIT License
