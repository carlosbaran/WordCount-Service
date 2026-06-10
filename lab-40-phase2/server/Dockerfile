FROM python:3.9-slim-buster

# Required packages
RUN pip install rpyc redis
WORKDIR /app
# Copy the texts into each container, no shared volume
COPY texts /data/texts
## Generate long text files during build (60x concatenation of base files)
RUN set -eux; \
		cd /data/texts; \
		: > LongForrestGump.txt; \
		: > LongOliverTwist.txt; \
		for i in $(seq 1 60); do \
			cat ForrestGump.txt >> LongForrestGump.txt; \
		done; \
		for i in $(seq 1 180); do \
			cat OliverTwist.txt >> LongOliverTwist.txt; \
		done
COPY server/server.py .
EXPOSE 18861
CMD ["python", "server.py"]