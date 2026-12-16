import sys

from src.webagent.config import ConfigError, load_config


def main() -> None:
    try:
        load_config()
    except ConfigError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
