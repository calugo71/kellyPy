# Purpose: Entry point for running the package as a module
# Usage: python -m betting

from betting.cli.commands import cli

if __name__ == '__main__':
    cli()
