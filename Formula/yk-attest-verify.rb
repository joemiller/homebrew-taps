# typed: false
# frozen_string_literal: true

class YkAttestVerify < Formula
  desc "Validate and enforce policy on YubiKey PIV and OpenPGP attestation certificates"
  homepage "https://github.com/joemiller/yk-attest-verify"
  version "0.2.22"

  on_macos do
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.22/yk-attest-verify_Darwin_amd64.tar.gz"
      sha256 "e1a2f4069047c7433c828d707b4fbd51938897c751a248109b67221f1892d2b8"

      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.22/yk-attest-verify_Darwin_arm64.tar.gz"
      sha256 "5846b1e2a843e13221617e7e0a820ed6c813dba8ae091243b1989e32765b8a21"

      def install
        bin.install "yk-attest-verify"
      end
    end
  end

  on_linux do
    if Hardware::CPU.intel? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.22/yk-attest-verify_Linux_amd64.tar.gz"
      sha256 "6dcf93564b1bc6a4f057d64de3de07f695f129db6a6945a9a47361725fc7faee"
      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.22/yk-attest-verify_Linux_arm64.tar.gz"
      sha256 "7d9392bee73c4f8a2f1a8be3597931389112424f520ca34ff538f2d8a835a32e"
      def install
        bin.install "yk-attest-verify"
      end
    end
  end
end
