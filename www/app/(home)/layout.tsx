// The home page draws its own header and footer, so it skips Fumadocs' home layout.
export default function Layout({ children }: LayoutProps<'/'>) {
  return children;
}
