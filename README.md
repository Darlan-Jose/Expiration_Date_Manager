# Expiration Date Manager

Sistema de gerenciamento de validade de produtos, com painel web para gerentes e API REST para integração com outros clientes (por exemplo, um app React Native).

- **Backend:** Django 6 + Django REST Framework
- **Autenticação da API:** JWT (SimpleJWT)
- **Banco de dados:** PostgreSQL
- **Interface web:** templates Django (app `gerente`)

## Pré-requisitos

- Python 3.12 ou superior
- PostgreSQL em execução
- Git

## 1. Clonar o repositório

Via HTTPS:

```bash
git clone https://github.com/Darlan-Jose/Expiration_Date_Manager.git
cd Expiration_Date_Manager
```

Ou via SSH:

```bash
git clone git@github.com:Darlan-Jose/Expiration_Date_Manager.git
cd Expiration_Date_Manager
```

## 2. Criar o ambiente virtual e instalar as dependências

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Configurar o PostgreSQL

Crie o banco e um usuário. Exemplo usando `psql`:

```sql
CREATE USER mystock WITH PASSWORD 'mystock';
CREATE DATABASE gerenciador_validades OWNER mystock;
```

Depois crie um arquivo `.env` na raiz do repositório (também funciona dentro de `distribuidora_lima/`) com as credenciais:

```env
DB_NAME=gerenciador_validades
DB_USER=mystock
DB_PASSWORD=mystock
DB_HOST=localhost
DB_PORT=5432
```

As variáveis são lidas automaticamente pelo `python-dotenv` em `distribuidora_lima/mysite/settings.py`. Se `DB_NAME` não for informado, o padrão é `gerenciador_validades`; os demais campos precisam ser preenchidos (exceto `DB_HOST` e `DB_PORT`, que têm padrões `localhost` e `5432`).

## 4. Executar as migrações

O projeto Django está dentro da pasta `distribuidora_lima/`, e o `manage.py` da raiz espera o módulo `mysite.settings`. Por isso, informe a pasta do projeto no `PYTHONPATH` antes de rodar os comandos.

Linux/macOS:

```bash
export PYTHONPATH="$PWD/distribuidora_lima"
python manage.py migrate
```

Windows (PowerShell):

```powershell
$env:PYTHONPATH = "$PWD\distribuidora_lima"
python manage.py migrate
```

Windows (CMD):

```bat
set PYTHONPATH=%CD%\distribuidora_lima
python manage.py migrate
```

> Alternativa: entre em `distribuidora_lima` e defina `DJANGO_SETTINGS_MODULE=mysite.settings` antes de rodar `python manage.py ...`.

## 5. Criar um usuário administrador

O modelo de usuário é customizado (`usuarios.Usuario`) e possui os campos `cpf` e `tipo_funcionario`. Para criar um superusuário já com esses dados preenchidos:

```bash
python manage.py shell -c "from usuarios.models import Usuario; Usuario.objects.create_superuser(username='admin', email='admin@example.com', password='senha-forte', cpf='00000000000', tipo_funcionario='ADMIN')"
```

Também é possível usar o comando padrão:

```bash
python manage.py createsuperuser
```

## 6. Rodar o servidor de desenvolvimento

```bash
python manage.py runserver
```

Acesse:

- Painel web: <http://127.0.0.1:8000/>
- Django Admin: <http://127.0.0.1:8000/admin/>
- API REST: <http://127.0.0.1:8000/api/>
- Token JWT: `POST /api/token/` e renovação em `POST /api/token/refresh/`

> Mantenha o `PYTHONPATH` configurado na mesma sessão do terminal. Se abrir um novo terminal, defina-o novamente.

## Comando de recálculo do nível de vencimento

O projeto possui o comando de gerenciamento `calcular_nivel_vencimento`, que recalcula o nível de vencimento dos lotes com base nos limites definidos na categoria de cada produto:

```bash
python manage.py calcular_nivel_vencimento
```

Há um exemplo de agendamento no Windows em `executar_nivel_venciomento_exemplo.bat`. Em Linux/macOS, o comando pode ser agendado via `cron`.

## Rodar os testes

Com o banco configurado:

```bash
python manage.py test
```

## Estrutura do repositório

```
.
├── manage.py                  # Entrada para os comandos Django (usa mysite.settings)
├── requirements.txt           # Dependências Python
├── executar_nivel_venciomento_exemplo.bat
└── distribuidora_lima/        # Projeto Django
    ├── manage.py
    ├── mysite/                # Configurações e URLs do projeto
    ├── usuarios/              # Usuário customizado e endpoints de usuários
    ├── produtos/              # Categorias, produtos, lotes, regras de desconto e API
    └── gerente/               # Interface web (login, CRUDs e relatórios)
```
