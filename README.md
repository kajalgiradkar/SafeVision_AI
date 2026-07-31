# SafeVision_AI
SafeVision AI is an AI-powered mobile application designed to assist visually impaired users in navigating their surroundings safely and independently.

The application features an AI Scene Understanding Assistant that uses the smartphone camera to analyze the environment and generate meaningful voice descriptions instead of simply detecting objects.

## Google Maps API Setup
SafeVision uses the Google Maps Directions API to generate route information. To enable this feature:

1. Create a file named `.env` in the repository root.
2. Add your Google Maps API key:

   ```env
   GOOGLE_MAPS_API_KEY=your_real_google_maps_api_key_here
   ```

3. Restart your terminal or editor so the new environment variables are loaded.

## Running the Navigation Assistant
From the repository root:

```bash
cd "C:/Users/Kajal/Desktop/SafeVisionAI/AI Accessibility + Safe Path Recomendation"
python main.py
```

If speech recognition fails, the app will prompt you for a manual destination input.

## Notes
- If the `.env` file is not configured, the application will print a message indicating the API key is missing or invalid.
- Make sure your Google Maps API key has Directions API access enabled.
