#!/bin/sh
# Writes the Homebrew formula for a published release, from that release's checksums.
# Usage: scripts/brew-formula.sh VERSION SHA256SUMS > packaging/homebrew/bldstat.rb
set -eu
version=${1:?usage: scripts/brew-formula.sh VERSION SHA256SUMS}
sums=${2:?usage: scripts/brew-formula.sh VERSION SHA256SUMS}
sum() {
    found=$(awk -v f="bldstat-$version-$1.tar.gz" '$2 == f { print $1 }' "$sums")
    [ "${#found}" = 64 ] || { echo "brew-formula: $sums has no checksum for $1 $version" >&2; exit 1; }
    printf '%s' "$found"
}
mac=$(sum macos-arm64)
arm=$(sum linux-arm64)
intel=$(sum linux-x86_64)
cat <<END
# Written by scripts/brew-formula.sh; change that script instead.
class Bldstat < Formula
  desc "One command for the everyday jobs of df, free, htop, iostat, sar and vnstat"
  homepage "https://github.com/joeneldeasis/bldstat"
  version "$version"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "https://github.com/joeneldeasis/bldstat/releases/download/v$version/bldstat-$version-macos-arm64.tar.gz"
    sha256 "$mac"
  end

  on_linux do
    on_arm do
      url "https://github.com/joeneldeasis/bldstat/releases/download/v$version/bldstat-$version-linux-arm64.tar.gz"
      sha256 "$arm"
    end
    on_intel do
      url "https://github.com/joeneldeasis/bldstat/releases/download/v$version/bldstat-$version-linux-x86_64.tar.gz"
      sha256 "$intel"
    end
  end

  def install
    bin.install "bldstat"
    bin.install_symlink "bldstat" => "bstat"
    man1.install "man/bldstat.1"
    man1.install_symlink "bldstat.1" => "bstat.1"
    bash_completion.install "completions/bldstat.bash" => "bldstat"
    bash_completion.install_symlink "bldstat" => "bstat"
    zsh_completion.install "completions/_bldstat"
    fish_completion.install "completions/bldstat.fish"
    fish_completion.install_symlink "bldstat.fish" => "bstat.fish"
    doc.install "README.md", "CHANGELOG.md", "LICENSE", "THIRD-PARTY-NOTICES.md", "third-party"
  end

  # Saves history every five minutes, only for those who switch it on.
  service do
    run [opt_bin/"bldstat", "record"]
    run_type :interval
    interval 300
  end

  test do
    assert_equal "bldstat #{version}", shell_output("#{bin}/bstat --version").strip
    assert_match "Filesystem", shell_output("#{bin}/bstat disk -h")
  end
end
END
