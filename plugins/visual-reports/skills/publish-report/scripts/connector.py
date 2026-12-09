"""Launch the managed connector using just its selected config and token file."""
import os
import sys


def main():
    cloudflared, config, token_file = sys.argv[1:]
    env = {name: value for name, value in os.environ.items() if not name.startswith("TUNNEL_")}
    command = [cloudflared, "tunnel", "--config", config, "--no-autoupdate", "--protocol", "http2",
               "run", "--token-file", token_file]
    os.execve(cloudflared, command, env)


if __name__ == "__main__":
    main()
