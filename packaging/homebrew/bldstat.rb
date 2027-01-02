# Written by scripts/brew-formula.sh; change that script instead.
class Bldstat < Formula
  desc "One command for the everyday jobs of df, free, htop, iostat, sar and vnstat"
  homepage "https://github.com/joeneldeasis/bldstat"
  version "0.4.2"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "https://github.com/joeneldeasis/bldstat/releases/download/v0.4.2/bldstat-0.4.2-macos-arm64.tar.gz"
    sha256 "9adf8652ae345115ddac4301097b23588c48f5d95b600f565f38bc481c7a2e51"
  end

  on_linux do
    on_arm do
      url "https://github.com/joeneldeasis/bldstat/releases/download/v0.4.2/bldstat-0.4.2-linux-arm64.tar.gz"
      sha256 "ce104701fb5b9b03eaa0873ee6726b940cab3807573d3131d9a7d63089d808c1"
    end
    on_intel do
      url "https://github.com/joeneldeasis/bldstat/releases/download/v0.4.2/bldstat-0.4.2-linux-x86_64.tar.gz"
      sha256 "1659cf0074d70ffdb852ff2d5b457777dffdb5894f294d4487454dbb5394bf13"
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
