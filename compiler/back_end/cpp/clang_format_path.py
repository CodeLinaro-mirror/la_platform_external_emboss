#  Copyright (C) 2026 The Android Open Source Project

#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at

#       http://www.apache.org/licenses/LICENSE-2.0

#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.

"""Locator for the clang-format binary used by the C++ back end.

=== Upstream file instructions ===============================================
This module is the single seam between Emboss and a concrete clang-format
binary. Downstream consumers that cannot use the upstream `clang-format`
PyPI package can replace this whole file -- and the matching pip dep in
the neighboring BUILD file -- with a shim that returns an alternative
clang-format path, without touching any other Emboss source.
==============================================================================

In Android, things are not typically formatted during build to save time, and
there's no need for a build time dependency on clang-format. To fix this
according to upstream preference, we've replaced the content of this file with
a script which writes a passthrough for clang-format and makes it executable.
This is a self-contained fix which allows the Emboss code generation to succeed
inside the build sandbox and then clean up properly.
"""

import os
import tempfile
import textwrap

# Hardcoded content of the dummy clang-format script.
# It acts as a pass-through filter.
_DUMMY_CLANG_FORMAT_CONTENT = textwrap.dedent("""\
#!/usr/bin/env python3
import sys
def main():
    # Pass-through stdin to stdout if stdin is piped.
    if not sys.stdin.isatty():
        try:
            sys.stdout.write(sys.stdin.read())
        except Exception as e:
            print(f"Dummy clang-format error: {e}", file=sys.stderr)
            return 1
    return 0
if __name__ == "__main__":
    sys.exit(main())
""")

def get_clang_format_path():
    """Writes a dummy clang-format to the temp directory and returns its path.

    Using tempfile ensures the build time TMPDIR set by Soong is respected
    and cleanup is automated.
     """
    tmp_dir = tempfile.gettempdir()
    tmp_path = os.path.join(tmp_dir, "emboss_dummy_clang_format")

    if not os.path.exists(tmp_path):
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(_DUMMY_CLANG_FORMAT_CONTENT)
            # File must be executable to act as clang-format.
            os.chmod(tmp_path, 0o755)
        except Exception:
            # Fallback if writing fails for some reason. The build will fail
            # later if this happens, which is expected.
            pass

    return tmp_path