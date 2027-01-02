FROM debian:trixie-slim
# git: file_info asks it who last changed a file; ca-certificates: single sign-on talks to the provider over https
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY kib /usr/local/bin/kib
# how an agent uses this server, served to it as skill://ki/SKILL.md
COPY skills /opt/kib/skills
ENV KI_SKILLS=/opt/kib/skills
# the journal and the keys made on the admin pages; the volume takes its owner from here
RUN install -d -o 10001 -g 10001 -m 700 /var/lib/kib
USER 10001
ENTRYPOINT ["/usr/local/bin/kib"]
