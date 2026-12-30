# typed: false
# frozen_string_literal: true

class YkAttestVerify < Formula
  desc "Validate and enforce policy on YubiKey PIV and OpenPGP attestation certificates"
  homepage "https://github.com/joemiller/yk-attest-verify"
  version "0.2.20"

  on_macos do
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.20/yk-attest-verify_Darwin_amd64.tar.gz"
      sha256 "2ae2bc049159e8574905169736697453191805cc9868e7d2dea36a0d6d01fed3"

      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.20/yk-attest-verify_Darwin_arm64.tar.gz"
      sha256 "35f4f4ec61bf88d2209f30c3b9ea22e4eddba8ec15b9ee13ec04cb2c84c0e3d3"

      def install
        bin.install "yk-attest-verify"
      end
    end
  end

  on_linux do
    if Hardware::CPU.intel? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.20/yk-attest-verify_Linux_amd64.tar.gz"
      sha256 "4848c2a593d674126221d5ed067378cdd0a0c81703e45dc46093376836dcbaa6"
      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.20/yk-attest-verify_Linux_arm64.tar.gz"
      sha256 "dd8ed792de1730c2da6c997d842b2d40096bc3495b4ab564305fff462ac67363"
      def install
        bin.install "yk-attest-verify"
      end
    end
  end
end
