# typed: false
# frozen_string_literal: true

class YkAttestVerify < Formula
  desc "Validate and enforce policy on YubiKey PIV and OpenPGP attestation certificates"
  homepage "https://github.com/joemiller/yk-attest-verify"
  version "0.2.21"

  on_macos do
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.21/yk-attest-verify_Darwin_amd64.tar.gz"
      sha256 "3988527e7832d5a9ddfe4927db0a1822b9cbe36e2222d68e82423b55bc30c153"

      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.21/yk-attest-verify_Darwin_arm64.tar.gz"
      sha256 "824462667e46d1a75987dbe5577c4bccd22822392d3f9a6e0b482a2385d07434"

      def install
        bin.install "yk-attest-verify"
      end
    end
  end

  on_linux do
    if Hardware::CPU.intel? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.21/yk-attest-verify_Linux_amd64.tar.gz"
      sha256 "5c82e108ca320d7e635814696d88ecee0e473f0e5968c3be6d61d85da0bb9d40"
      def install
        bin.install "yk-attest-verify"
      end
    end
    if Hardware::CPU.arm? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/yk-attest-verify/releases/download/v0.2.21/yk-attest-verify_Linux_arm64.tar.gz"
      sha256 "5d7cb22c816968c2f57bfcf89389b55a83bd8f5f3439d9a739517dc52d5eab97"
      def install
        bin.install "yk-attest-verify"
      end
    end
  end
end
