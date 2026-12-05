# KCC -- the self-hosted KingCobra compiler
PREFIX  ?= /usr/local
DESTDIR ?=

all: bootstrap

bootstrap:                 ## rebuild bin/kcs with itself and check the fixed point
	sh bootstrap.sh

embed:                     ## regenerate src/builtins_src.kc after editing src/builtins.kc
	sh contrib/embed-builtins.sh

macos:                     ## build bin/kcs.macos (kcs for macOS: a Mach-O x86-64 executable) and bin/kcs.exe (Windows) with the installed kcs
	bin/kcs src/main.kc --target=macos -o bin/kcs.macos
	bin/kcs src/main.kc --target=windows -o bin/kcs.exe

test:                      ## run the regression suite
	sh tests/run.sh

seed:                      ## rebuild bin/kcs from the KingCobra repository (KINGCOBRA_REPO=...)
	sh contrib/stage0/rebuild-seed.sh

install: bin/kcs           ## install kcs, its man page and bash completion under $(PREFIX)
	install -d $(DESTDIR)$(PREFIX)/bin $(DESTDIR)$(PREFIX)/share/man/man1 $(DESTDIR)$(PREFIX)/share/bash-completion/completions
	install -m 755 bin/kcs $(DESTDIR)$(PREFIX)/bin/kcs
	install -m 644 man/kcs.1 $(DESTDIR)$(PREFIX)/share/man/man1/kcs.1
	install -d $(DESTDIR)$(PREFIX)/share/kcs/lib
	install -m 644 lib/*.kc $(DESTDIR)$(PREFIX)/share/kcs/lib/
	install -m 644 contrib/kcs.bash-completion $(DESTDIR)$(PREFIX)/share/bash-completion/completions/kcs
	install -d $(DESTDIR)$(PREFIX)/share/zsh/site-functions $(DESTDIR)$(PREFIX)/share/fish/vendor_completions.d
	install -m 644 contrib/kcs.zsh-completion $(DESTDIR)$(PREFIX)/share/zsh/site-functions/_kcs
	install -m 644 contrib/kcs.fish-completion $(DESTDIR)$(PREFIX)/share/fish/vendor_completions.d/kcs.fish

completions:               ## regenerate contrib/*-completion from the compiler's own option table
	bin/kcs completions bash > contrib/kcs.bash-completion
	bin/kcs completions zsh > contrib/kcs.zsh-completion
	bin/kcs completions fish > contrib/kcs.fish-completion

uninstall:
	rm -rf $(DESTDIR)$(PREFIX)/share/kcs; rm -f $(DESTDIR)$(PREFIX)/share/zsh/site-functions/_kcs $(DESTDIR)$(PREFIX)/share/fish/vendor_completions.d/kcs.fish $(DESTDIR)$(PREFIX)/bin/kcs $(DESTDIR)$(PREFIX)/share/man/man1/kcs.1 $(DESTDIR)$(PREFIX)/share/bash-completion/completions/kcs

clean:
	rm -rf build

.PHONY: all bootstrap embed test seed completions install uninstall clean
