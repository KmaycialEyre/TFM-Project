FROM public.ecr.aws/docker/library/python:3.11-slim

WORKDIR /app
COPY requirements.txt /app
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir awscli

COPY reaction /app/reaction

RUN mkdir -p /app/scripts
COPY scripts/__init__.py /app/scripts
COPY scripts/constants.py /app/scripts
COPY scripts/utils.py /app/scripts
COPY scripts/modules /app/scripts/modules

COPY graphs/pe_model_2.rx /app

RUN mkdir -p /app/scripts/pe
COPY scripts/pe/*.py /app/scripts/pe
COPY scripts/pe/HT-PAMDA.csv /app/scripts/pe
COPY scripts/pe/models /app/scripts/pe/models

RUN apt-get update && apt-get install -y patch libgomp1 zip
COPY *.patch /tmp
WORKDIR /usr/local/lib/python3.11/site-packages/
RUN patch -p0 < /tmp/rs3.patch
RUN patch -p0 < /tmp/sglearn.patch
RUN apt-get purge -y patch && apt-get autoremove -y

WORKDIR /app
COPY DESIGN_PE.py /app
COPY DESIGN_PE_entrypoint.sh /app
COPY weights /app/weights

RUN python DESIGN_PE.py smoke
CMD [ "sh", "DESIGN_PE_entrypoint.sh" ]
