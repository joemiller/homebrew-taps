# typed: false
# frozen_string_literal: true

class Gmachine < Formula
  desc "Manage cloud machines on Google Cloud Platform"
  homepage "https://github.com/joemiller/gmachine"
  version "0.0.5"

  on_macos do
    if Hardware::CPU.arm?
      url "https://github.com/joemiller/gmachine/releases/download/v0.0.5/gmachine_darwin_arm64.tar.gz"
      sha256 "a995223fde84ec43be63f8236cd7c21c6367e2d035f1485dddb70ea57d23c79f"

      def install
        bin.install "gmachine"
      end
    end
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/gmachine/releases/download/v0.0.5/gmachine_darwin_amd64.tar.gz"
      sha256 "a6cf584e6700cc3f3b1c9de6adca4d1def8ff65758e0ba2defb1aaa250f9d736"

      def install
        bin.install "gmachine"
      end
    end
  end

  on_linux do
    if Hardware::CPU.arm? && Hardware::CPU.is_64_bit?
      url "https://github.com/joemiller/gmachine/releases/download/v0.0.5/gmachine_linux_arm64.tar.gz"
      sha256 "8be16314f1c638c75ad34860843a4945b77ec9f223921ae10815715b19a9b405"

      def install
        bin.install "gmachine"
      end
    end
    if Hardware::CPU.intel?
      url "https://github.com/joemiller/gmachine/releases/download/v0.0.5/gmachine_linux_amd64.tar.gz"
      sha256 "bd214de7b8d8f0ef479729d04581559b735780d901f393afc84ae79536c4881b"

      def install
        bin.install "gmachine"
      end
    end
  end
end
