from engine.state_machine import ContentStatus


def main() -> None:
    print("CHALAIN GHOOMNE Studio — foundation scaffold")
    print("Workflow states:")
    for status in ContentStatus:
        print(f"- {status.value}")


if __name__ == "__main__":
    main()
