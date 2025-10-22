# Spring Boot E-commerce CRUD API (Sample)

## What this is
A simple Spring Boot 3 application providing CRUD REST endpoints for products.
Uses H2 in-memory database so it runs without external DB setup.

## Run locally
Requirements: Java 17, Maven
```bash
mvn spring-boot:run
```
API base: `http://localhost:8080/api/products`

## Build jar
```bash
mvn clean package -DskipTests
java -jar target/springboot-ecommerce-crud-0.0.1-SNAPSHOT.jar
```

## Docker
Build and run:
```bash
mvn clean package -DskipTests
docker build -t springboot-ecommerce-crud .
docker run -p 8080:8080 springboot-ecommerce-crud
```

## OpenAPI UI
Visit `http://localhost:8080/swagger-ui/index.html` after app starts.
