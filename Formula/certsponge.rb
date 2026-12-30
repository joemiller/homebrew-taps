# typed: false
# frozen_string_literal: true

class Certsponge < Formula
  desc "Utility for splitting Vault's PKI output into one or more files containing the private key, certificate, and CA data"
  homepage "https://github.com/joemiller/certsponge"
  version "0.0.3"

  on_macos do
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/certsponge/releases/download/v0.0.3/certsponge_darwin_amd64.tar.gz"
      sha256 "b34d6e3ea14e0e998508eab93ad4b69f86a843e53cfe8c409bcbda9875af76eb"

      def install
        bin.install "certsponge"
      end
    end
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/certsponge/releases/download/v0.0.3/certsponge_darwin_arm64.tar.gz"
      sha256 "3b4507f53c25b8eaa0763ee7e19d6362287acb30a0ddea9f1054ab18b1f604f0"

      def install
        bin.install "certsponge"
      end
    end
  end

  on_linux do
    if Hardware::CPU.arm? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/certsponge/releases/download/v0.0.3/certsponge_linux_arm64.tar.gz"
      sha256 "8ef6865ef06f41408d0f7ee9caa609c096410700919d18fec51c27c3eea5eb18"

      def install
        bin.install "certsponge"
      end
    end
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/certsponge/releases/download/v0.0.3/certsponge_linux_amd64.tar.gz"
      sha256 "8529fcca1cb55f26e15b4a3f1a5c71ce3c25a578e974569e95ce379fe675982e"

      def install
        bin.install "certsponge"
      end
    end
  end
end
