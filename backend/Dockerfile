
FROM maven:3.9-eclipse-temurin-21 AS build

WORKDIR /app

COPY pom.xml .
COPY src ./src

RUN mvn clean package -DskipTests

FROM eclipse-temurin:21-jre

WORKDIR /app

# Import TiDB CA certificate into Java truststore
COPY certs/tidb-ca.pem /tmp/tidb-ca.pem

RUN keytool -importcert \
    -noprompt \
    -trustcacerts \
    -alias tidb-ca \
    -file /tmp/tidb-ca.pem \
    -keystore "$JAVA_HOME/lib/security/cacerts" \
    -storepass changeit \
    && rm /tmp/tidb-ca.pem

COPY --from=build /app/target/*.jar app.jar

EXPOSE 8080

ENTRYPOINT ["java", "-jar", "app.jar"]
