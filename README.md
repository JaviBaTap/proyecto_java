🚛 RutaLimpia - Plataforma Distribuida de Gestión de Retiros y Rutas

RutaLimpia es una solución empresarial nativa en la nube desarrollada bajo una arquitectura de microservicios y componentes Serverless (FaaS) sobre Amazon Web Services (AWS). El sistema permite gestionar solicitudes de retiro, asignación de flotas, optimización de rutas y procesamiento asíncrono de eventos a escala.

🏗️ Arquitectura del Sistema

La plataforma combina contenedores orquestados para los servicios de negocio centrales y servicios gestionados en la nube para el desacoplamiento asíncrono y la resiliencia:

[ Cliente / Postman ]
         │
         ▼
 [ API Gateway / Gateway Service ]  ──► Autenticación y enrutamiento (Puerto 8080)
         │
         ├──► [ Microservicio Auth ]
         ├──► [ Microservicio Solicitudes ] ──► Publica eventos ──► [ Amazon SQS ]
         ├──► [ Microservicio Flota ]                                    │
         └──► [ Microservicio Rutas ]                                    ▼
                                                           [ AWS Lambda (FaaS) ]
                                                                         │
                                                                         ▼
                                                       Procesamiento y respaldo en
                                                        [ Amazon S3 & CloudWatch ]


Componentes Principales

Microservicios (Spring Boot / Java 17):

gateway: Punto de entrada único (API Gateway) que centraliza peticiones y protege los servicios internos.

auth: Gestión de identidad, tokens y control de acceso.

solicitudes: Recepción y ciclo de vida de solicitudes de retiro.

flota: Administración de vehículos y disponibilidad de conductores.

rutas: Cálculo y asignación de recorridos operativos.

Servicios Cloud (AWS):

Amazon EC2: Infraestructura de cómputo donde se ejecutan los contenedores de los microservicios.

Amazon SQS (solicitudes-asignacion): Cola de mensajería para procesar de forma asíncrona las asignaciones sin bloquear el flujo principal.

AWS Lambda (RutaLimpia-ProcesarAsignaciones): Función serverless disparada automáticamente por eventos de SQS (Event Source Mapping) para coordinar las asignaciones con el backend.

Amazon S3 (rutalimpia-archivos-2026): Almacenamiento seguro de respaldos y reportes del sistema.

Amazon CloudWatch: Monitoreo centralizado de logs, métricas de invocación y latencia.

### Configuración de bases de datos

El proyecto contempla dos configuraciones de base de datos:

- **H2:** base de datos en memoria utilizada para desarrollo local y pruebas. Su información puede reiniciarse al detener la aplicación.
- **MySQL 8.4:** base de datos utilizada en el entorno Docker Compose. Los datos se mantienen mediante un volumen persistente de Docker.

Para ejecutar los microservicios individualmente en el entorno local, se utiliza la configuración de H2, si está habilitada en el servicio correspondiente.

Para ejecutar el sistema completo mediante Docker Compose, se utiliza MySQL 8.4.

La configuración de conexión depende del entorno de ejecución de cada microservicio.

📋 Requisitos Previos

Docker (v24.0+) y Docker Compose (v2.20+)

Java JDK 17 y Maven (para compilación local)

Git

Cuenta en AWS con permisos para EC2, SQS, Lambda, S3 e IAM.

🚀 Despliegue en Entorno Local (Docker Compose)

Clonar el repositorio:

git clone https://github.com/JaviBaTap/proyecto_java.git
cd proyecto_java


Construir y levantar todos los contenedores:

docker compose up -d --build


Verificar el estado de los contenedores:

docker compose ps


Probar endpoints principales (a través del Gateway):

Gateway Health / Rutas: http://localhost:8080/api/rutas

Solicitudes: http://localhost:8080/api/solicitudes

Flota: http://localhost:8080/api/flota

🐝 Orquestación y Escalabilidad con Docker Swarm

Para garantizar alta disponibilidad, tolerancia a fallos y escalamiento horizontal en entornos productivos, el sistema utiliza Docker Swarm.

1. Inicializar el Clúster (Nodo Manager)

En el servidor principal (ej. instancia EC2 Manager), inicializa el modo Swarm:

docker swarm init --advertise-addr <IP_PRIVADA_MANAGER>


Este comando generará un token de unión (docker swarm join --token ...).

2. Añadir Nodos Worker

En cada nodo trabajador adicional, ejecuta el comando obtenido en el paso anterior para unirlo al clúster:

docker swarm join --token <SWMTKN-1-...> <IP_PRIVADA_MANAGER>:2377


Para verificar los nodos conectados desde el Manager:

docker node ls


3. Desplegar el Stack de Servicios

Utiliza el archivo docker-compose.yml adaptado para desplegar la pila completa en el clúster:

docker stack deploy -c docker-compose.yml rutalimpia


Verifica los servicios distribuidos y sus réplicas:

docker stack services rutalimpia


4. Escalabilidad Dinámica

Ajusta el número de réplicas de cualquier microservicio en tiempo real según la demanda de carga sin tiempo de inactividad (zero-downtime):

# Escalar hacia arriba (ej. 3 réplicas para el servicio de solicitudes)
docker service scale rutalimpia_solicitudes=3

# Escalar hacia abajo
docker service scale rutalimpia_solicitudes=1


⚡ Arquitectura Serverless (SQS + AWS Lambda)

El flujo asíncrono desacopla la creación de solicitudes de su asignación operativa:

Productor (SQS): Cuando ingresa una nueva solicitud de retiro, se envía un mensaje JSON a la cola solicitudes-asignacion:

{
  "solicitudId": 105,
  "zona": "Norte",
  "prioridad": "ALTA"
}


Consumidor (AWS Lambda): La función RutaLimpia-ProcesarAsignaciones (Python 3.12) está vinculada mediante un Event Source Mapping a la cola SQS.

Integración: Al recibir el evento, Lambda extrae el payload y realiza una petición HTTP hacia el endpoint del backend expuesto en EC2 (RUTALIMPIA_API_URL), registrando toda la traza en CloudWatch Logs.

Prueba Rápida de la Función Serverless

Desde la consola de AWS SQS (o mediante AWS CLI):

aws sqs send-message \
  --queue-url https://sqs.us-east-1.amazonaws.com/<ACCOUNT_ID>/solicitudes-asignacion \
  --message-body '{"solicitudId": 999, "accion": "ASIGNAR_RUTA"}'


Luego, verifica en CloudWatch > Log groups > /aws/lambda/RutaLimpia-ProcesarAsignaciones que el evento fue procesado correctamente.

🔄 Pipeline CI/CD (GitHub Actions)

El repositorio cuenta con integración y despliegue continuo configurado en .github/workflows/ci-cd.yml. Cada push a la rama main ejecuta automáticamente:

Build & Test: Compilación de los microservicios Java y ejecución de pruebas unitarias.

Docker Build: Validación de Dockerfile y construcción de imágenes optimizadas.

Cloud Provisioning: Verificación de infraestructura en AWS (colas SQS y buckets S3).

Deploy: Conexión segura vía SSH a la instancia EC2 y actualización de los contenedores en ejecución.

Secretos Requeridos en GitHub (Settings > Secrets and variables > Actions)

AWS_ACCESS_KEY_ID

AWS_SECRET_ACCESS_KEY

AWS_SESSION_TOKEN

EC2_HOST

EC2_SSH_KEY

👥 Autores

Proyecto desarrollado para la asignatura: Diseño y Construcción de Soluciones Nativas en Nube (JVY0101) - Duoc UC.
Por Javiera Bañares
