FROM python:3.9-slim-buster

# Required packages
RUN pip install rpyc
WORKDIR /app

# Copy the texts into each container for test_fault_tolerance.py only
COPY texts /data/texts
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

# Copy all client Python sources (client and tests)
COPY client/*.py ./
RUN pip install redis
CMD ["python", "client.py"]