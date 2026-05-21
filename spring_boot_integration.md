# Spring Boot Integration

This guide shows how to connect your Spring Boot backend repository:

```text
https://github.com/devsaxena817/Nutrifit-AI-Calorie-Tracker-Backend.git
```

to the deployed Python Gemini food-analysis service on Render.

## Architecture

```text
Frontend / Mobile App
        |
        v
Spring Boot Backend
        |
        | multipart image request
        v
Python FastAPI Service on Render
        |
        | image + prompt
        v
Google Gemini
```

The Python service handles image analysis only. Your Spring Boot backend can handle authentication, users, history, database storage, and frontend-facing APIs.

## Render API URL

After deployment, your Render service URL will look like:

```text
https://nutrifit-ai-calorie-tracker-backend.onrender.com
```

The image analysis endpoint is:

```text
POST /api/analyze-food
```

Full URL:

```text
https://nutrifit-ai-calorie-tracker-backend.onrender.com/api/analyze-food
```

## Spring Boot Configuration

Add this to `application.properties`:

```properties
nutrifit.ai-service.base-url=https://your-render-service.onrender.com
```

Or in `application.yml`:

```yaml
nutrifit:
  ai-service:
    base-url: https://your-render-service.onrender.com
```

Use an environment variable in production if preferred:

```properties
nutrifit.ai-service.base-url=${NUTRIFIT_AI_SERVICE_BASE_URL}
```

## Add RestTemplate Bean

Create or update a config class:

```java
package com.nutrifit.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestTemplate;

@Configuration
public class RestClientConfig {

    @Bean
    public RestTemplate restTemplate() {
        return new RestTemplate();
    }
}
```

## DTO For Python Response

Create `FoodAnalysisResponse.java`:

```java
package com.nutrifit.dto;

public class FoodAnalysisResponse {
    private boolean success;
    private String filename;
    private String contentType;
    private String analysis;

    public boolean isSuccess() {
        return success;
    }

    public void setSuccess(boolean success) {
        this.success = success;
    }

    public String getFilename() {
        return filename;
    }

    public void setFilename(String filename) {
        this.filename = filename;
    }

    public String getContentType() {
        return contentType;
    }

    public void setContentType(String contentType) {
        this.contentType = contentType;
    }

    public String getAnalysis() {
        return analysis;
    }

    public void setAnalysis(String analysis) {
        this.analysis = analysis;
    }
}
```

## Service Class

Create `FoodAnalysisClient.java`:

```java
package com.nutrifit.service;

import com.nutrifit.dto.FoodAnalysisResponse;
import java.io.IOException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.multipart.MultipartFile;

@Service
public class FoodAnalysisClient {

    private final RestTemplate restTemplate;
    private final String aiServiceBaseUrl;

    public FoodAnalysisClient(
            RestTemplate restTemplate,
            @Value("${nutrifit.ai-service.base-url}") String aiServiceBaseUrl
    ) {
        this.restTemplate = restTemplate;
        this.aiServiceBaseUrl = aiServiceBaseUrl;
    }

    public FoodAnalysisResponse analyzeFood(MultipartFile file) throws IOException {
        String url = aiServiceBaseUrl + "/api/analyze-food";

        ByteArrayResource imageResource = new ByteArrayResource(file.getBytes()) {
            @Override
            public String getFilename() {
                return file.getOriginalFilename();
            }
        };

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        body.add("file", imageResource);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.MULTIPART_FORM_DATA);

        HttpEntity<MultiValueMap<String, Object>> requestEntity =
                new HttpEntity<>(body, headers);

        ResponseEntity<FoodAnalysisResponse> response = restTemplate.postForEntity(
                url,
                requestEntity,
                FoodAnalysisResponse.class
        );

        return response.getBody();
    }
}
```

## Controller Example

Create or update `FoodAnalysisController.java`:

```java
package com.nutrifit.controller;

import com.nutrifit.dto.FoodAnalysisResponse;
import com.nutrifit.service.FoodAnalysisClient;
import java.io.IOException;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/food")
public class FoodAnalysisController {

    private final FoodAnalysisClient foodAnalysisClient;

    public FoodAnalysisController(FoodAnalysisClient foodAnalysisClient) {
        this.foodAnalysisClient = foodAnalysisClient;
    }

    @PostMapping(value = "/analyze", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public FoodAnalysisResponse analyzeFood(@RequestPart("file") MultipartFile file)
            throws IOException {
        return foodAnalysisClient.analyzeFood(file);
    }
}
```

Your frontend can now call the Spring Boot endpoint:

```text
POST /api/food/analyze
```

Spring Boot will forward the image to the Python Render service.

## Test With Curl

Test Python service directly:

```bash
curl -X POST "https://your-render-service.onrender.com/api/analyze-food" \
  -F "file=@food.jpg"
```

Test through Spring Boot:

```bash
curl -X POST "http://localhost:8080/api/food/analyze" \
  -F "file=@food.jpg"
```

## Production Checklist

- Add `GEMINI_API_KEY` only in Render environment variables.
- Keep `.env` out of GitHub.
- Replace `CORS_ORIGINS=*` with your real domain when you know it.
- Store analysis history in your Spring Boot database if users need previous scans.
- Add authentication in Spring Boot if scans should belong to logged-in users.
- Add request size limits in Spring Boot that match `MAX_IMAGE_SIZE_MB`.
