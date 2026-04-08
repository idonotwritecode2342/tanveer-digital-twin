# Deployment Guide

## Railway Deployment

### Step 1: Sign Up
1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub account
3. Create a new project

### Step 2: Connect Repository
1. Click **New Project**
2. Select **Deploy from GitHub repo**
3. Authorize Railway to access your GitHub repositories
4. Select your health-digital-twin repository

### Step 3: Configure Environment Variables
In the Railway dashboard:
1. Go to **Variables** tab
2. Add a new variable:
   - **Name**: `HEALTH_API_TOKEN`
   - **Value**: Your Health API token (from the health-api dashboard)
   - **Generate**: false

### Step 4: Deploy
Railway will automatically:
1. Detect the `Dockerfile`
2. Build the container using Nixpacks
3. Deploy the application
4. Provide a public URL

### Step 5: Verify Deployment
1. Open the provided Railway URL
2. You should see the 3D health digital twin visualization
3. Check the side panel for your health metrics

## GitHub Deployment Options

### Option A: GitHub Pages (Static)
This is a dynamic Flask app, so GitHub Pages won't work directly.

### Option B: GitHub Actions + Railway
Create a workflow that triggers Railway deployment:

```yaml
name: Deploy to Railway

on:
  push:
    branches: [ main ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Deploy to Railway
        run: |
          curl -X POST \
            -H "Authorization: Bearer ${{ secrets.RAILWAY_TOKEN }}" \
            -H "Content-Type: application/json" \
            https://api.railway.app/graphql \
            -d '{"query": "mutation { deploymentDeploy(projectId: \"...\", environmentId: \"...\", serviceId: \"...\") { id } }" }'
```

## Local Docker Deployment

### Using Docker Compose
```bash
# Create .env file with your token
echo "HEALTH_API_TOKEN=your_token_here" > .env

# Start the application
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the application
docker-compose down
```

### Using Docker directly
```bash
# Build the image
docker build -t health-digital-twin .

# Run the container
docker run -d \
  -p 5000:5000 \
  -e HEALTH_API_TOKEN=your_token_here \
  --name health-twin \
  health-digital-twin
```

## Production Considerations

### Security
- Never commit your `HEALTH_API_TOKEN` to version control
- Use environment variables or secret management
- Enable HTTPS in production

### Scaling
- Increase workers in `gunicorn` command if needed
- Use a reverse proxy (Nginx) for production

### Monitoring
- Railway provides built-in monitoring
- Check logs in Railway dashboard
- Set up alerts for deployment failures

## Troubleshooting

### Build Failures
- Check that `Dockerfile` syntax is correct
- Verify Python version compatibility
- Ensure all dependencies are in `requirements.txt`

### Runtime Errors
- Check environment variables are set
- Verify Health API token is valid
- Check Railway logs for specific error messages

### Performance Issues
- Increase Gunicorn workers if needed
- Consider using a CDN for static assets
- Enable browser caching for Three.js assets