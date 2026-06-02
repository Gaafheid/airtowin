import logging
import sys
from airtowin.supervisor import Supervisor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)


def main():
    sup = Supervisor()
    sup.start()


if __name__ == "__main__":
    main()
