# ShadowRealm-OS Command Not Found
# System-wide interactive Bash handler

command_not_found_handle() {
    local cmd="$1"
    local response=""

    case "$cmd" in
        sl)
            response="It's ls, genius."
            ;;
        sduo|sudoo)
            response="You can't even spell sudo correctly?"
            ;;
        got)
            response="Git. Not got. You're not a pirate."
            ;;
        pritn|prnt)
            response="Your printer isn't the problem. Your typing is."
            ;;
        exiit|exi)
            response="Even leaving is too difficult for you."
            ;;
        cleer)
            response="The terminal is dirty, and so is your spelling."
            ;;
        instal)
            response="One L short of a working command."
            ;;
        updtae)
            response="Your updates are delayed by your typing."
            ;;
        pyhton|pythno)
            response="Python. The snake is smarter than you."
            ;;
        mkdr)
            response="You couldn't even make a directory correctly."
            ;;
        *)
            response=$(shuf -n 1 /usr/local/share/shadowrealm/insults.txt)
            printf '\n\033[1;31m[ShadowRealm-OS]\033[0m %s\n\n' "$response" >&2

            # Preserve Debian command suggestions.
            if [[ -x /usr/lib/command-not-found ]]; then
                /usr/lib/command-not-found -- "$cmd"
            elif [[ -x /usr/share/command-not-found/command-not-found ]]; then
                /usr/share/command-not-found/command-not-found -- "$cmd"
            else
                printf '%s: command not found\n' "$cmd" >&2
            fi

            return 127
            ;;
    esac

    printf '\n\033[1;31m[ShadowRealm-OS]\033[0m %s\n\n' "$response" >&2
    return 127
}