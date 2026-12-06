# Starship prompt for interactive bash (root, and users who keep bash); zsh users get it from ~/.zshrc. Skipped on the
# text console, which has no Nerd Font.
if [ -n "${BASH_VERSION:-}" ] && [ -n "${PS1:-}" ] && [ "${TERM:-dumb}" != linux ] && [ "${TERM:-dumb}" != dumb ] \
   && command -v starship >/dev/null 2>&1; then
	. /usr/share/ishtar-desktop/starship-init
fi
