REGISTRY ?= ghcr.io/shelmamunir-commits
TAG ?= latest

.PHONY: up down build push deploy test sizes cluster images skenario1 skenario2 skenario3

up:
	docker compose -f docker/docker-compose.yml up -d --build

down:
	docker compose -f docker/docker-compose.yml down

build:
	docker build -f docker/frontend.Dockerfile -t $(REGISTRY)/gambutsiaga-frontend:$(TAG) .
	docker build -f docker/backend-api.Dockerfile -t $(REGISTRY)/gambutsiaga-backend-api:$(TAG) .
	docker build -f docker/model-service.Dockerfile -t $(REGISTRY)/gambutsiaga-model-service:$(TAG) .

push:
	docker push $(REGISTRY)/gambutsiaga-frontend:$(TAG)
	docker push $(REGISTRY)/gambutsiaga-backend-api:$(TAG)
	docker push $(REGISTRY)/gambutsiaga-model-service:$(TAG)

sizes:
	docker images --filter=reference='$(REGISTRY)/gambutsiaga-*'

deploy:
	kubectl apply -f k8s/

test:
	curl -sf http://localhost:8001/health && curl -sf http://localhost:8000/health

cluster:
	minikube start --driver=docker --cpus=4 --memory=6g
	minikube addons enable metrics-server

images: build
	minikube image load $(REGISTRY)/gambutsiaga-frontend:$(TAG)
	minikube image load $(REGISTRY)/gambutsiaga-backend-api:$(TAG)
	minikube image load $(REGISTRY)/gambutsiaga-model-service:$(TAG)

skenario1 skenario2 skenario3:
    python experiments/run.py $(subst skenario,,$@)
