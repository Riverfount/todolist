# TodoList API

Clean Architecture · FastAPI · Dishka · PostgreSQL · SQLAlchemy · Alembic · JWT

## Estrutura do Projeto

```
todolist/
├── src/
│   ├── domain/                         # Núcleo — zero dependências externas
│   │   ├── entities/
│   │   │   └── models.py               # User, Task (com collect_events)
│   │   ├── value_objects/
│   │   │   └── email.py                # Email, HashedPassword
│   │   ├── repositories/
│   │   │   └── ports.py                # UserPort, TaskPort, RefreshTokenPort (ABCs)
│   │   ├── events.py                   # UserRegistered, TaskCreated, TaskCompleted...
│   │   └── exceptions.py               # EmailAlreadyTaken, TaskNotFound...
│   │
│   ├── application/                    # Orquestração — depende só de domain/
│   │   ├── interfaces/
│   │   │   └── ports.py                # EventPort, SecurityPort (ABCs)
│   │   ├── schemas/
│   │   │   └── schemas.py              # Input/Output Pydantic (agnósticos de HTTP)
│   │   └── use_cases/
│   │       └── use_cases.py            # RegisterUser, Login, CreateTask...
│   │
│   ├── adapters/                       # Tradutores entre mundo externo e domínio
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── routers/
│   │   │   │   │   ├── users.py        # POST /api/v1/users/
│   │   │   │   │   ├── auth.py         # POST /api/v1/auth/login|refresh|logout
│   │   │   │   │   └── tasks.py        # CRUD /api/v1/tasks/
│   │   │   │   ├── schemas/
│   │   │   │   │   └── http_schemas.py # Request/Response HTTP com validações FastAPI
│   │   │   │   └── dependencies.py     # get_current_user_id (JWT → UUID)
│   │   │   └── exception_handlers.py   # DomainException → HTTP status
│   │   ├── repositories/
│   │   │   ├── repositories.py         # UserRepository, TaskRepository (SQLAlchemy)
│   │   │   └── mapper.py               # ORM Model ↔ Domain Entity
│   │   └── external/
│   │       ├── security.py             # JWTSecurity (bcrypt + jose)
│   │       └── publisher.py            # LogEventPublisher
│   │
│   ├── infrastructure/                 # Montagem do sistema
│   │   ├── config/
│   │   │   └── settings.py             # Settings (Pydantic BaseSettings)
│   │   ├── database/
│   │   │   └── models/
│   │   │       └── orm.py              # UserModel, TaskModel, RefreshTokenModel
│   │   └── providers/
│   │       └── providers.py            # Dishka Providers (APP + REQUEST scope)
│   │
│   └── main.py                         # FastAPI app factory + Dishka setup
│
├── tests/
│   ├── domain/
│   │   └── test_entities.py            # Testes unitários puros (sem mocks)
│   └── application/
│       └── test_use_cases.py           # Testes com pytest-mock (create_autospec)
│
├── alembic/
│   ├── env.py                          # Async Alembic config
│   └── versions/                       # Migration files
│
├── alembic.ini
├── pyproject.toml
├── docker-compose.yml
└── .env.example
```

## Quickstart

```bash
# 1. Copiar configuração
cp .env.example .env

# 2. Subir PostgreSQL
make db-up

# 3. Instalar dependências
make install-dev

# 4. Rodar migrations
make migrate

# 5. Iniciar API
make dev

# 6. Rodar testes
make test
```

> Todos os comandos disponíveis: `make help`

## Endpoints

| Método | Rota | Auth | Descrição |
|--------|------|------|-----------|
| POST | /api/v1/users/ | ❌ | Registrar usuário |
| POST | /api/v1/auth/login | ❌ | Obter tokens JWT |
| POST | /api/v1/auth/refresh | ❌ | Rotacionar refresh token |
| POST | /api/v1/auth/logout | ❌ | Revogar refresh token |
| POST | /api/v1/tasks/ | ✅ | Criar tarefa |
| GET | /api/v1/tasks/ | ✅ | Listar tarefas (filtros: status, priority) |
| GET | /api/v1/tasks/{id} | ✅ | Buscar tarefa |
| PATCH | /api/v1/tasks/{id} | ✅ | Atualizar tarefa |
| POST | /api/v1/tasks/{id}/complete | ✅ | Marcar como concluída |
| DELETE | /api/v1/tasks/{id} | ✅ | Deletar tarefa |

Documentação interativa disponível em `http://localhost:8000/docs`

## Decisões Arquiteturais

- **Dois níveis de schemas Pydantic**: `application/schemas/` (Input/Output, agnósticos de HTTP) e `adapters/api/v1/schemas/` (Request/Response, específicos de HTTP). O router converte explicitamente entre os dois.
- **Ports & Adapters**: interfaces ABCs com sufixo `Port` no domínio; implementações concretas nos adapters.
- **Collect & Dispatch**: entidades coletam eventos; use cases os despacham após `save()`.
- **Dishka**: IoC container com `APP scope` para singletons (engine, security) e `REQUEST scope` para objetos por requisição (session, repositories, use cases).
- **Mapper explícito**: `UserMapper` e `TaskMapper` traduzem entre ORM models e entidades de domínio — mudanças no schema do banco não tocam o domínio.
