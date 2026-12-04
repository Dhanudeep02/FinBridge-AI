import type { ReactNode } from "react";

interface CardProps {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
}

export function Card({ title, subtitle, actions, children }: CardProps) {
  return (
    <section className="fb-card">
      <div className="fb-card-header">
        <div>
          <h2 className="fb-card-title">{title}</h2>
          {subtitle ? <p className="fb-card-subtitle">{subtitle}</p> : null}
        </div>
        {actions ? <div className="fb-card-actions">{actions}</div> : null}
      </div>
      <div className="fb-card-body">{children}</div>
    </section>
  );
}

