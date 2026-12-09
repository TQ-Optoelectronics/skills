"""Launch the managed connector using just its selected config and token file."""
import os
import sys


def main():
    cloudflared, config, token_file = sys.argv[1:]
    env = os.environ.copy()
    for name in ("TUNNEL_TOKEN", "TUNNEL_TOKEN_FILE", "TUNNEL_CONFIG", "TUNNEL_ORIGIN_CERT",
                 "TUNNEL_CRED_FILE", "TUNNEL_CRED_CONTENTS"):
        env.pop(name, None)
    command = [cloudflared, "tunnel", "--config", config, "--no-autoupdate", "run", "--token-file", token_file]
    os.execve(cloudflared, command, env)


if __name__ == "__main__":
    main()
