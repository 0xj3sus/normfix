# norm_fix
![42](https://img.shields.io/badge/42-1337-black)

Fix most 42 Norm errors in your `.c` and `.h` files with one command, then see the errors you still need to fix yourself.

It uses [norminette](https://github.com/42school/norminette) (the official checker) and [c_formatter_42](https://github.com/cacharle/c_formatter_42) (a community formatter). This is a student tool, not an official 42 project.

## Requirements

- Python 3.10 or newer
- `gcc` or `cc` (recommended, used for the safety check)

## Install

```bash
git clone https://github.com/0xj3sus/norm_fix.git ~/norm_fix
python3 -m venv ~/norm_fix/venv
~/norm_fix/venv/bin/pip install -U norminette c_formatter_42
```

Add this alias to `~/.zshrc` (or `~/.bashrc`):

```bash
alias normfix='PATH="$HOME/norm_fix/venv/bin:$PATH" python3 "$HOME/norm_fix/norm_fix.py"'
```

Then open a new terminal.

## Use

Commit your work first, then go to your project folder:

```bash
normfix --check .     # preview, changes nothing
normfix .             # fix all .c and .h files
norminette            # check the result
```

You can also give single files or folders:

```bash
normfix main.c src/
```

If a file has no 42 header, the script asks for your login and email. You can also give them in the command:

```bash
normfix --login yourlogin --email yourlogin@student.1337.ma .
```

| Option | Meaning |
|---|---|
| `--check` | Show what would happen without writing files |
| `--login` | Your 42 login, for a new header |
| `--email` | Your student email, for a new header |

## What it fixes

- Tabs, spaces, braces and empty lines
- Declaration and assignment on one line (`int i = 0;`)
- Return parentheses and `main(void)`
- A missing 42 header
- A missing include guard in `.h` files

## What you fix yourself

- `for` loops and other forbidden structures
- Comments inside functions
- Functions that are too long, or have too many variables or parameters
- Bad names

## Safety

- Before changing a file, it saves a copy as `file.c.bak` (or `file.h.bak`). An existing backup is not overwritten.
- If a `.c` file compiles, it is skipped when the fix would change the compiled object file. For `.h` files, it only checks that the file still compiles.
- If a file is marked `not compile-checked`, check it yourself.
- No tool is perfect. Review the changes with `git diff`, run `make` and test your program.

Remove the backups when you are sure everything works:

```bash
find . -type f \( -name "*.c.bak" -o -name "*.h.bak" \) -delete
```

To keep them out of git, add `*.bak` to your `.gitignore`.

## Update

```bash
git -C ~/norm_fix pull
~/norm_fix/venv/bin/pip install -U norminette c_formatter_42
```
