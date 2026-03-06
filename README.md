# net_health_push

pyATS network health check — before/after config push with markmap visualisation.

## Project Structure
```
net_health_push/
├── health_check.py       # main script
├── health_job.py         # pyATS job runner (Xpresso compatible)
├── requirements.txt
├── pytest.ini
├── config/
│   └── testbed.yaml      # device credentials & connection settings
├── utils/
│   └── helpers.py        # shared helper functions
├── tests/
│   └── test_health_check.py  # 5 QA tests
├── reports/              # auto-generated output
│   ├── health_report.json
│   └── health_markmap.md
└── logs/                 # pyATS task logs
```

## Setup
```bash
pip install -r requirements.txt
```

## Run health check
```bash
# Plain python
python health_check.py

# Custom config file
NET_PUSH_CONFIG_PATH=/path/to/config.txt python health_check.py

# Via pyATS job (generates TaskLog.html for Xpresso)
pyats run job health_job.py --testbed-file config/testbed.yaml
```

## Run QA tests
```bash
pytest tests/ -v
```

## View markmap
Paste `reports/health_markmap.md` into https://markmap.js.org/repl
