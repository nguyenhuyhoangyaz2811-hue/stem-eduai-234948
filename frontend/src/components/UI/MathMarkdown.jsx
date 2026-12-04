import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { cn } from '../../constants/stemConstants';

/**
 * Hiển thị văn bản học thuật Markdown kèm bảng biểu GFM và công thức LaTeX ($...$, $$...$$)
 * thông qua cây AST của ReactMarkdown (an toàn trước XSS).
 */
export default function MathMarkdown({ content, inline = false, className }) {
  if (!content) return null;

  if (inline) {
    return (
      <span className={cn('inline-math-md', className)}>
        <ReactMarkdown
          remarkPlugins={[remarkGfm, remarkMath]}
          rehypePlugins={[rehypeKatex]}
          components={{
            p: ({ children }) => <span>{children}</span>,
          }}
        >
          {String(content)}
        </ReactMarkdown>
      </span>
    );
  }

  return (
    <div className={cn('academic-prose', className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
        {String(content)}
      </ReactMarkdown>
    </div>
  );
}
