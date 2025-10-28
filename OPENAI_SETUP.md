# OpenAI API Setup Guide

## 🚀 Quick Setup with OpenAI API

Your Multi-Agent Code Analysis & Documentation System is now configured to use **OpenAI API** instead of Azure OpenAI, making it easier to use with your existing OpenAI API keys.

## 📋 Setup Steps

### 1. Get Your OpenAI API Key

1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Sign in or create an account
3. Navigate to **API Keys** section
4. Click **"Create new secret key"**
5. Copy your API key (starts with `sk-`)

### 2. Configure Environment Variables

Create a `.env` file in your project root:

```env
# OpenAI API Configuration
OPENAI_API_KEY=sk-your-actual-api-key-here
OPENAI_MODEL=gpt-3.5-turbo

# Optional: Use GPT-4 for better results (more expensive)
# OPENAI_MODEL=gpt-4

# Database (SQLite for minimal setup)
DATABASE_URL=sqlite:///./code_analysis.db

# JWT Security
SECRET_KEY=your-super-secret-jwt-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# File Upload
MAX_FILE_SIZE_MB=100
UPLOAD_DIR=./uploads
TEMP_DIR=./temp

# Application
DEBUG=True
CORS_ORIGINS=["http://localhost:3000", "http://127.0.0.1:3000"]

# Optional: Langfuse for token tracking
LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://cloud.langfuse.com
```

### 3. Install Dependencies

```bash
# Install minimal dependencies
pip install -r requirements-minimal.txt

# Or install all dependencies
pip install -r requirements.txt
```

### 4. Run the System

```bash
# Start the system
python main.py

# Or use the startup script
python start_system.py
```

### 5. Test the System

```bash
# Run the test script
python test_system.py
```

## 🔧 Model Options

### GPT-3.5-turbo (Recommended for most use cases)
- **Cost**: ~$0.002 per 1K tokens
- **Speed**: Fast
- **Quality**: Good for most documentation tasks
- **Configuration**: `OPENAI_MODEL=gpt-3.5-turbo`

### GPT-4 (For higher quality results)
- **Cost**: ~$0.03 per 1K tokens (15x more expensive)
- **Speed**: Slower
- **Quality**: Excellent for complex analysis
- **Configuration**: `OPENAI_MODEL=gpt-4`

### GPT-4-turbo (Best balance)
- **Cost**: ~$0.01 per 1K tokens
- **Speed**: Fast
- **Quality**: Excellent
- **Configuration**: `OPENAI_MODEL=gpt-4-turbo-preview`

## 💰 Cost Estimation

For a typical codebase analysis:

- **Small project** (10-20 files): ~$0.10 - $0.50
- **Medium project** (50-100 files): ~$0.50 - $2.00
- **Large project** (200+ files): ~$2.00 - $10.00

*Costs depend on code complexity and chosen model*

## 🧪 Testing Your Setup

### 1. Test API Connection

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
     -H "Content-Type: application/json" \
     -d '{
       "email": "test@example.com",
       "username": "testuser",
       "password": "testpassword123"
     }'
```

### 2. Create a Test Project

```bash
curl -X POST "http://localhost:8000/api/v1/projects/" \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -F "name=Test Project" \
     -F "description=A test project" \
     -F "target_personas=[\"sde\", \"pm\"]" \
     -F "source_type=github" \
     -F "source_url=https://github.com/user/repo"
```

### 3. Start Analysis

```bash
curl -X POST "http://localhost:8000/api/v1/analysis/start/PROJECT_UUID" \
     -H "Authorization: Bearer YOUR_TOKEN"
```

## 🔍 Monitoring Usage

### With Langfuse (Recommended)

1. Sign up at [Langfuse](https://langfuse.com/)
2. Get your public and secret keys
3. Add them to your `.env` file
4. Monitor token usage and costs in the Langfuse dashboard

### Without Langfuse

- Check OpenAI usage dashboard at [OpenAI Platform](https://platform.openai.com/usage)
- Monitor costs and set usage limits

## 🚨 Important Notes

1. **API Key Security**: Never commit your API key to version control
2. **Usage Limits**: Set usage limits in OpenAI dashboard to avoid unexpected charges
3. **Rate Limits**: OpenAI has rate limits - large projects may need to be processed in batches
4. **Token Limits**: GPT-3.5-turbo has a 4K context window, GPT-4 has 8K-32K depending on model

## 🆘 Troubleshooting

### Common Issues

1. **"Invalid API Key"**
   - Check your API key is correct
   - Ensure it starts with `sk-`
   - Verify it's not expired

2. **"Rate Limit Exceeded"**
   - Wait a few minutes and try again
   - Consider using a different model
   - Process smaller batches

3. **"Insufficient Quota"**
   - Check your OpenAI account billing
   - Add payment method if needed
   - Increase usage limits

### Getting Help

- Check the API documentation at `/api/docs`
- Review logs for error messages
- Test with minimal setup first
- Use the test script to verify functionality

## 🎯 Next Steps

1. **Test with a small project** first
2. **Monitor costs** in OpenAI dashboard
3. **Configure Langfuse** for detailed tracking
4. **Scale up** to larger projects
5. **Deploy to production** when ready

---

**Ready to analyze your first codebase?** 🚀

Run `python main.py` and start creating projects!
