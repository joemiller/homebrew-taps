# typed: false
# frozen_string_literal: true

class YkAttestVerify < Formula
  desc "Validate and enforce policy on YubiKey PIV and OpenPGP attestation certificates"
  homepage "https://github.com/joemiller/yk-attest-verify"
  version "0.2.19"

  on_macos do
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.19/yk-attest-verify_Darwin_amd64.tar.gz"
      sha256 "2b4ae50e9ae734745c6a9b76f8a3b802f4546cb00cf8ac6348da9cc2936b6f75"

      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.19/yk-attest-verify_Darwin_arm64.tar.gz"
      sha256 "1257551caa2b06b1611ff9a18457cc5f8661bc6a631566f2192187e30bb1a201"

      def install
        bin.install "yk-attest-verify"
      end
    end
  end

  on_linux do
    if Hardware::CPU.intel? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.19/yk-attest-verify_Linux_amd64.tar.gz"
      sha256 "1e57c0ac042ee4d27fe18315b7d3b650a36534dfaf518b6c77bad29328b008ad"
      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.19/yk-attest-verify_Linux_arm64.tar.gz"
      sha256 "86cc2b664c418f055e380f1f324e4c7c41caf1151030d5fcb7c49755e3b834f6"
      def install
        bin.install "yk-attest-verify"
      end
    end
  end
end
