# typed: false
# frozen_string_literal: true

class Certin < Formula
  desc "Certin is a Go library and CLI for quickly creating keys and certificates for use as test fixtures."
  homepage "https://github.com/joemiller/certin"
  version "0.3.7"

  on_macos do
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/certin/releases/download/v0.3.7/certin_darwin_amd64.tar.gz"
      sha256 "705a65655feefbbb5a7c0c269bb970294e5b9732e24b165b423387e122831fb0"

      def install
        bin.install "certin"
      end
    end
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/certin/releases/download/v0.3.7/certin_darwin_arm64.tar.gz"
      sha256 "7cba48d097c91dfe9f99e2bc26665b0955b21cbd8c37c65c641a32679060d152"

      def install
        bin.install "certin"
      end
    end
  end

  on_linux do
    if Hardware::CPU.intel?
      if Hardware::CPU.is_64_bit?
        url "https://github.com/joemiller/certin/releases/download/v0.3.7/certin_linux_amd64.tar.gz"
        sha256 "7229ab4701081e7082f2f96c0a3d3587cb0fb97292a114f75842cad7b09d3530"

        def install
          bin.install "certin"
        end
      end
    end
    if Hardware::CPU.arm?
      if Hardware::CPU.is_64_bit?
        url "https://github.com/joemiller/certin/releases/download/v0.3.7/certin_linux_arm64.tar.gz"
        sha256 "e132cbe39cfad69667a86d328c0a5f56c825c9f04d871849d304c39c69812410"

        def install
          bin.install "certin"
        end
      end
    end
  end
end
