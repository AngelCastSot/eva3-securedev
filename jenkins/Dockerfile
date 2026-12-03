FROM jenkins/jenkins:lts-jdk17
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates git docker-cli python3 python3-pip python3-venv \
 && rm -rf /var/lib/apt/lists/*
RUN jenkins-plugin-cli --plugins git workflow-aggregator pipeline-stage-view junit timestamper ws-cleanup
USER root
