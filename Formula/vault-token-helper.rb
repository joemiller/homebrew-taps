# typed: false
# frozen_string_literal: true

class VaultTokenHelper < Formula
  desc "Cross-platform @hashicorp Vault token helper"
  homepage "https://github.com/joemiller/vault-token-helper"
  version "0.3.7"

  on_macos do
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/vault-token-helper/releases/download/v0.3.7/vault-token-helper_0.3.7_darwin_arm64.tar.gz"
      sha256 "b189c277db8c547f74680555ce2d153ccb56e083ff225e7329093705721834d6"

      def install
        bin.install "vault-token-helper"
      end
    end
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/vault-token-helper/releases/download/v0.3.7/vault-token-helper_0.3.7_darwin_amd64.tar.gz"
      sha256 "5b2d8e2825b43540404190357fd7d0661622cf4507932dbf29b49d2efd4d5c45"

      def install
        bin.install "vault-token-helper"
      end
    end
  end

  on_linux do
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/vault-token-helper/releases/download/v0.3.7/vault-token-helper_0.3.7_linux_amd64.tar.gz"
      sha256 "2d9ee9301283a321b4e2536ea3aa1f04a5a5ec14d07c063800b22f0c381ca10b"

      def install
        bin.install "vault-token-helper"
      end
    end
  end

  depends_on "hashicorp/tap/vault"

  def caveats; <<~EOS
    Run this to create the ~/.vault file. This will configure vault to use the token helper:

      vault-token-helper enable
  EOS
  end
end
