# Written by scripts/brew-formula.sh; change that script instead.
class Bldstat < Formula
  desc "One command for the everyday jobs of df, free, htop, iostat, sar and vnstat"
  homepage "https://github.com/joeneldeasis/bldstat"
  version "0.4.1"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "https://github.com/joeneldeasis/bldstat/releases/download/v0.4.1/bldstat-0.4.1-macos-arm64.tar.gz"
    sha256 "886003093c798262e096c011b2a0d2ce5d2fde94b360f64721828097ecc99a1e"
  end

  on_linux do
    on_arm do
      url "https://github.com/joeneldeasis/bldstat/releases/download/v0.4.1/bldstat-0.4.1-linux-arm64.tar.gz"
      sha256 "ab5d0e15601dc919c377ded5e85ede5697e7b6400b44d119fd6ba6f018d2cddd"
    end
    on_intel do
      url "https://github.com/joeneldeasis/bldstat/releases/download/v0.4.1/bldstat-0.4.1-linux-x86_64.tar.gz"
      sha256 "3c0fe0c7ad5494851c9f7e7a369155347ce5cfa4e372b93a37756a0878967ff1"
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
