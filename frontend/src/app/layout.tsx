import {Workspace} from "@/components/workspace";
import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = {title:'Project Intelligence | AI Risk Advisor', description:'Document intelligence workspace'};
export default function RootLayout({children}: Readonly<{children:React.ReactNode}>) {return <html lang="en"><body><Workspace>{children}</Workspace></body></html>}
